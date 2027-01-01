"""The notebooks that the server runs: the classic sidebar, and one file at a time from the folder that the reader chose."""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from secrets import token_urlsafe
from urllib.parse import urlsplit

from marimo._ast.load import get_notebook_status
from marimo._ast.parse import MarimoFileError
from marimo._server.host.record import discover_hosts
from marimo._utils.scripts import read_pyproject_from_script

from .proxy import HOST

CLASSIC = Path(__file__).with_name("sidebar.py")
SETTINGS = (
    Path(os.environ.get("APPDATA") or os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "qmm-server"
)
CACHED, ONLINE = {"UV_OFFLINE": "1"}, {}  # how uv finds the packages of a notebook
DIALOG = """
import tkinter
from tkinter.filedialog import askdirectory
window = tkinter.Tk()
window.withdraw()
window.attributes("-topmost", True)
print(askdirectory(title="Choose the folder of your notebooks", mustexist=True), end="")
"""


def is_notebook(file):
    """Whether a file is a marimo notebook, even one with mistakes in its code."""
    try:
        return file.is_file() and get_notebook_status(str(file)).status not in ("empty", "invalid")
    except (MarimoFileError, UnicodeError, OSError):
        return False


def supervised(*command, **options):
    """Start a command that ends with everything it started when its standard input closes, or when this process dies."""
    supervisor = [sys.executable, "-P", "-m", "qmm_server.supervise"]
    # In a group of its own, so that Ctrl+C reaches only this server, which saves the open notebook first.
    group = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    return subprocess.Popen(
        [*supervisor, *command], stdin=subprocess.PIPE, start_new_session=True, creationflags=group, **options
    )


class Notebook:
    """A notebook that marimo runs in an environment with the packages that the file lists."""

    def __init__(self, file, mode, address, *attempts):
        """mode is marimo's run or edit. uv tries each of the attempts in turn to find the packages."""
        self.file, self.mode, self.address, self.attempts = file, mode, address, attempts
        self.home = file.parent
        self.token = token_urlsafe(32)
        self.changing = threading.RLock()
        self.process = None
        self.start()

    def start(self):
        """Start marimo, or start it again after it ended."""
        with self.changing:
            self._end()
            self.left = list(self.attempts)
            self._start()

    def _start(self):
        self.id, self.up, self.seen = None, False, False
        with socket.create_server((HOST, 0)) as free:
            self.port = free.getsockname()[1]
        self.folder = tempfile.TemporaryDirectory(prefix="qmm-server-", ignore_cleanup_errors=True)
        self.log = Path(self.folder.name, "log")
        with self.log.open("wb") as log:
            self.process = supervised(
                *(sys.executable, "-P", "-m", "marimo", "-q", "--log-level", "error"),
                *(self.mode, str(self.file), "--sandbox", "--headless", "--host", HOST, "--port", str(self.port)),
                *("--base-url", self.address, "--token-password-file", "-"),
                *(("--watch", "--skip-update-check") if self.mode == "edit" else ()),
                stdout=log,
                stderr=subprocess.STDOUT,
                cwd=self.file.parent,
                env=os.environ | self.left.pop(0),
            )
        self.process.stdin.write(self.token.encode() + b"\n")  # not in the command, which other programs can read
        self.process.stdin.flush()

    def ask(self, path, token=None, **headers):
        """marimo's answer and its status. With headers it is a request to change something."""
        connection = HTTPConnection(HOST, self.port, timeout=10)
        try:
            headers = {"Content-Type": "application/json", **headers} if headers else {}
            headers["Authorization"] = f"Bearer {token or self.token}"
            method, body = ("POST", "{}") if len(headers) > 1 else ("GET", None)
            connection.request(method, path, body, headers)
            answer = connection.getresponse()
            return answer.status, json.load(answer)
        except HTTPException as error:
            raise OSError(str(error)) from None
        finally:
            connection.close()

    def stage(self):
        """starting, loading, running, stopped or failed. A start that failed is tried again while there is another way."""
        with self.changing:
            stage = self._stage()
            if stage == "failed" and self.left:
                self._end()
                self._start()
                return "starting"
            return stage

    def _stage(self):
        if self.process.poll() is not None:
            return "stopped" if self.up else "failed"
        try:
            self.up = self.up or self.ask(f"{self.address}/health")[0] == 200
            if self.mode == "run":
                return "running" if self.up else "starting"
            # marimo loads a notebook when its page opens, and drops what is typed there before that is done. It lists a
            # page a moment before it gives the notebook the id that a save needs.
            sessions = self.ask(f"{self.address}/api/sessions")[1].values() if self.up else []
            notebooks = {session["notebook_id"]: session["path"] for session in sessions if session["notebook_id"]}
            for number, path in notebooks.items():
                if path == str(self.file):
                    self.id = number
                elif number == self.id:  # the reader gave the file a new name on marimo's page
                    self.file = Path(path)
            if notebooks:
                return "running"
        except (OSError, ValueError):
            if self.id:
                return "running"  # it was, so a save has to try and say what is wrong
        if re.search(r"^\s*(×|error:) ", self.said(), re.MULTILINE):  # uv could not install the packages
            return "failed"
        return "loading" if self.up else "starting"

    def said(self):
        """The last lines that uv and marimo wrote."""
        try:
            return self.log.read_bytes()[-3000:].decode(errors="replace").strip()
        except OSError:
            return ""  # it is closed

    def save(self):
        """Write unsaved changes to the file. marimo would also write an unchanged notebook, over a newer file, so look first."""
        if self.mode == "run" or self.stage() != "running":
            return
        if self.file.parent != self.home:  # given another folder on marimo's page
            raise ValueError(f"{self.file.name} is no longer in {self.home}, so it was not saved.")
        time.sleep(0.5)  # the last words typed are still on their way to marimo
        try:
            host = next(host for host in discover_hosts() if host.url.startswith(f"http://{HOST}:{self.port}/"))
            for session in self.ask(f"{self.address}/api/sessions")[1].values():
                path = f"{urlsplit(host.url).path}/notebooks/{session['notebook_id']}/save"

                def save(path=path, **condition):
                    return self.ask(path, host.token, **{"Idempotency-Key": token_urlsafe(), **condition})

                document = save(**{"If-Match": '"none"'})[1]["document"]  # refused, with the state of the notebook
                if document["etag"] != document["saved_etag"]:
                    status, answer = save()
                    if status != 200:
                        raise ValueError(answer.get("detail", "marimo refused"))
        except (OSError, ValueError, LookupError, StopIteration) as error:
            raise ValueError(f"{self.file.name} could not be saved: {str(error) or 'marimo did not answer'}.") from None
        if not self.file.exists():
            raise ValueError(f"{self.file.name} is no longer in {self.file.parent}, so it could not be saved.")

    def close(self):
        with self.changing:
            self.left = []
            self._end()

    def _end(self):
        if self.process:
            self.process.stdin.close()
            self.process.wait()
            self.folder.cleanup()


class Launcher:
    """Opens, saves and closes the reader's notebooks. Each public method is a request that the Builder's page can make."""

    def __init__(self, address, folder=None):
        self.address = address
        self.notebook = self.dialog = self.folder = None
        self.changing = threading.RLock()
        if folder:
            self._choose(folder)
        else:
            try:
                self._choose((SETTINGS / "folder.txt").read_text("utf-8"))
            except (OSError, ValueError):
                pass  # none chosen yet, or it is gone

    def _choose(self, path):
        folder = Path(path.strip().strip("'\"")).expanduser()
        if not folder.is_absolute():
            raise ValueError("Give the whole path of the folder, such as ~/Documents/notebooks.")
        if not folder.is_dir():
            raise ValueError(f"There is no folder at {path}.")
        self.folder = folder.resolve()

    def _file(self, name):
        """The file with a name in the folder. A link to a file somewhere else is not in the folder."""
        if not self.folder:
            raise ValueError("Choose a folder first.")
        file = (self.folder / name).resolve()
        if file.parent != self.folder:
            raise ValueError(f"{name} is not in {self.folder}.")
        return file

    def state(self):
        folder = str(self.folder) if self.folder else None
        notebook = self.notebook
        if notebook is None:
            return {"stage": "none", "folder": folder}
        return {"stage": notebook.stage(), "name": notebook.file.name, "said": notebook.said(), "folder": folder}

    def files(self, folder=None):
        """The notebooks in the folder, after changing to another folder when one is given."""
        if folder:
            self._choose(folder)
            try:
                SETTINGS.mkdir(parents=True, exist_ok=True)
                (SETTINGS / "folder.txt").write_text(str(self.folder), "utf-8")
            except OSError:
                pass  # then the next start asks again
        try:
            names = sorted(file.name for file in self.folder.glob("*.py") if is_notebook(file)) if self.folder else []
        except OSError as error:
            raise ValueError(f"{self.folder} could not be read: {error.strerror}.") from None
        return {"folder": str(self.folder) if self.folder else None, "files": names}

    def choose(self):
        """The folder that the reader picks in the system's dialog, or none when they cancel."""
        self.cancel()
        dialog = self.dialog = supervised(
            sys.executable, "-P", "-c", DIALOG, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        )
        folder = dialog.stdout.read().decode().strip()
        if dialog.wait() and dialog is self.dialog:
            raise ValueError("The folder window did not open here. Type the path of the folder instead.")
        return {"folder": folder or None}

    def cancel(self):
        """Put the dialog away."""
        dialog, self.dialog = self.dialog, None
        if dialog and dialog.poll() is None:
            dialog.stdin.close()
        return self.state()

    def open(self, name):
        """Open a notebook in place of the one that is open."""
        file = self._file(name)
        if not file.exists():
            raise ValueError(f"{name} is no longer in {self.folder}.")
        if not is_notebook(file):
            raise ValueError(f"{name} is not a marimo notebook. Choose a .py file made with marimo.")
        try:
            read_pyproject_from_script(file.read_text("utf-8"))
        except ValueError as error:
            raise ValueError(f"The list of packages at the top of {name} could not be read: {error}.") from None
        with self.changing:
            self.close()
            self.notebook = Notebook(file, "edit", self.address, ONLINE, CACHED)
        return self.state()

    def save(self):
        """Save the open notebook. With none open, save a copy of the classic sidebar, which the reader can open and change."""
        if self.notebook:
            self.notebook.save()
            return self.state()
        number, file = 1, self._file("qmm_analysis.py")
        while file.exists():
            number += 1
            file = self._file(f"qmm_analysis_{number}.py")
        try:
            shutil.copyfile(CLASSIC, file)
        except OSError as error:
            raise ValueError(f"{file.name} could not be saved in {self.folder}: {error.strerror}.") from None
        return {**self.state(), "copy": file.name}

    def close(self, anyway=False):
        """Save the notebook and end marimo. When it cannot be saved it stays open, unless it should close anyway."""
        with self.changing:
            if self.notebook:
                if not anyway:
                    self.notebook.save()
                self.notebook.close()
                self.notebook = None
        return self.state()
