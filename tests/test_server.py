"""The server: who may ask for what, which files it touches, and that Open, Save, Close and the proxy do all they say.

Run from the repository root:

    uv run --with pytest pytest tests/test_server.py
"""

import json
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
from http.client import HTTPConnection
from secrets import token_urlsafe
from types import SimpleNamespace
from urllib.parse import urlsplit

import psutil
import pytest
import uvicorn
from marimo._server.host.record import discover_hosts
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route, WebSocketRoute
from websockets.exceptions import ConnectionClosed, InvalidStatus
from websockets.sync.client import connect

from qmm_server import app, notebooks
from qmm_server.notebooks import CACHED, CLASSIC, ONLINE, Launcher, Notebook

NOTEBOOK = """\
# /// script
# dependencies = ["marimo==0.26.1"]
# ///
import marimo

app = marimo.App()


@app.cell
def _():
    x = 1


if __name__ == "__main__":
    app.run()
"""


def wait(for_what, seconds):
    end = time.monotonic() + seconds
    while not (done := for_what()) and time.monotonic() < end:
        time.sleep(0.05)
    return done


@pytest.fixture(autouse=True)
def settings(tmp_path, monkeypatch):
    monkeypatch.setattr(notebooks, "SETTINGS", tmp_path / "settings")


@pytest.fixture
def folder(tmp_path):
    folder = (tmp_path / "mine").resolve()
    folder.mkdir()
    (folder / "one.py").write_text(NOTEBOOK)
    (folder / "script.py").write_text("print(1)\n")
    return folder


@pytest.fixture
def serve():
    """Serves an app on a free port until the test ends."""
    running = []

    def start(site):
        own = socket.create_server(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(site, log_level="error", timeout_graceful_shutdown=1))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [own]})
        thread.start()
        running.append((server, thread))
        assert wait(lambda: server.started, 10)
        return own.getsockname()[1]

    yield start
    for server, thread in running:
        server.should_exit = True
        thread.join()


def request(port, path, body=None, method=None, **headers):
    connection = HTTPConnection("127.0.0.1", port, timeout=20)
    headers = {name.replace("_", "-"): value for name, value in headers.items()}
    connection.request(method or ("GET" if body is None else "POST"), path, body, headers)
    answer = connection.getresponse()
    return answer, answer.read().decode()


def scope(path, host="localhost:3400", client="127.0.0.1", origin=None):
    headers = [(b"host", host.encode())] + ([(b"origin", origin.encode())] if origin else [])
    return {"type": "http", "path": path, "client": (client, 5), "headers": headers}


@pytest.mark.parametrize("path", ["/", "/analysis/classic/", "/analysis/file/", "/analysis/launcher/open"])
def test_only_pages_of_this_server_get_an_answer(path):
    assert app.refusal(scope(path)) is None
    assert app.refusal(scope(path, origin="http://localhost:3400")) is None
    assert app.refusal(scope(path, "[::1]:3400", "::1")) is None
    for other in ("http://evil.example", "http://localhost:9999", "null"):
        assert app.refusal(scope(path, origin=other)) == "This request came from another site."
    assert "by its number" in app.refusal(scope(path, "evil.example:3400"))  # a made-up name that leads here


def test_another_computer_sees_the_sidebar_but_opens_no_files():
    def remote(path, client="100.64.0.9", host="100.64.0.1:3400"):
        return app.refusal(scope(path, host, client))

    assert [remote(path) for path in ("/", "/analysis/classic/", "/analysis/libraries/x.js")] == [None] * 3
    for path in ("/analysis/file/", "/analysis/file/ws", "/analysis/launcher/state", "/analysis/launcher/open"):
        assert remote(path) == app.ELSEWHERE
        assert remote(path, host="localhost:3400") == app.ELSEWHERE  # it can say any name
        assert remote(path, client="127.0.0.1") == app.ELSEWHERE


def test_a_taken_port_gives_way_only_when_it_was_not_asked_for(monkeypatch):
    with socket.create_server(("", 0)) as other:  # on every address, which leaves 127.0.0.1 free on a Mac
        taken = other.getsockname()[1]
        monkeypatch.setattr(app, "PORT", taken)
        with app.listen("127.0.0.1") as own:
            assert own.getsockname()[1] != taken
        with pytest.raises(SystemExit, match=f"Port {taken} is in use"):
            app.listen("127.0.0.1", taken)
    with pytest.raises(SystemExit, match="could not listen on 192.0.2.1"):
        app.listen("192.0.2.1")


def test_files_stay_in_the_chosen_folder(folder, tmp_path):
    (tmp_path / "outside.py").write_text(NOTEBOOK)
    (folder / "link.py").symlink_to(tmp_path / "outside.py")
    launcher = Launcher("/analysis/file")
    for ask in (launcher.save, lambda: launcher.open("one.py")):
        with pytest.raises(ValueError, match="Choose a folder first"):
            ask()
    assert launcher.files() == {"folder": None, "files": []}
    for path, problem in (
        ("mine", "whole path"),
        (str(tmp_path / "none"), "no folder"),
        (str(folder / "one.py"), "no folder"),
    ):
        with pytest.raises(ValueError, match=problem):
            launcher.files(path)

    assert launcher.files(f' "{folder}" ')["files"] == ["link.py", "one.py"]
    for name in ("../outside.py", str(tmp_path / "outside.py"), "link.py", "..", ""):
        with pytest.raises(ValueError, match="is not in"):
            launcher.open(name)
    for name, problem in (("none.py", "no longer in"), ("script.py", "not a marimo notebook")):
        with pytest.raises(ValueError, match=problem):
            launcher.open(name)
    (folder / "one.py").write_text(NOTEBOOK.replace('["marimo==0.26.1"]', "["))
    with pytest.raises(ValueError, match="list of packages"):
        launcher.open("one.py")
    assert launcher.notebook is None
    assert Launcher("/analysis/file").folder == folder  # the next start remembers it


def test_a_copy_never_replaces_a_file(folder):
    launcher = Launcher("/analysis/file", str(folder))
    assert [launcher.save()["copy"] for _ in range(2)] == ["qmm_analysis.py", "qmm_analysis_2.py"]
    assert (folder / "qmm_analysis_2.py").read_text() == CLASSIC.read_text()


def test_requests_and_websockets_pass_through(serve, folder):
    async def page(request):
        seen = {name: request.headers.get(name) for name in ("authorization", "origin", "cookie")}
        body = (await request.body()).decode()
        response = PlainTextResponse(
            json.dumps({**seen, "path": request.scope["raw_path"].decode(), "query": request.url.query, "body": body}),
            201,
        )
        response.set_cookie("a", "1")
        response.set_cookie("b", "2")
        return response

    async def echo(websocket):
        await websocket.accept()
        await websocket.send_text(f"{websocket.headers['authorization']} {websocket.url.query}")
        await websocket.send_text(await websocket.receive_text())
        await websocket.send_bytes(await websocket.receive_bytes())
        await websocket.close(4003, "MARIMO_ALREADY_CONNECTED")

    paths = [Route("/analysis/classic/{rest:path}", page, methods=["GET", "POST"])]
    upstream = serve(Starlette(routes=[*paths, WebSocketRoute("/analysis/classic/ws", echo)]))
    classic = SimpleNamespace(port=upstream, token="secret", stage=lambda: "running", close=lambda: None)
    port = serve(app.make_app(Launcher("/analysis/file", str(folder)), classic))

    answer, text = request(
        port, "/analysis/classic/a%20b?c=%2F", "text", Origin=f"http://127.0.0.1:{port}", Cookie="d=3"
    )
    path = {"path": "/analysis/classic/a%20b", "query": "c=%2F"}
    seen = {"authorization": "Bearer secret", "origin": None, "cookie": "d=3", **path, "body": "text"}
    assert (answer.status, json.loads(text)) == (201, seen)
    assert [cookie[:3] for cookie in answer.headers.get_all("set-cookie")] == ["a=1", "b=2"]
    assert answer.headers["content-security-policy"] == "frame-ancestors 'self'"

    address, large = f"ws://127.0.0.1:{port}/analysis/classic/ws?e=5", "x" * 3_000_000
    with connect(address, max_size=None) as page:
        assert page.recv() == "Bearer secret e=5"
        page.send(large)
        assert page.recv() == large
        page.send(large.encode())
        assert page.recv() == large.encode()
        with pytest.raises(ConnectionClosed) as closed:
            page.recv()
        assert (closed.value.rcvd.code, closed.value.rcvd.reason) == (4003, "MARIMO_ALREADY_CONNECTED")
    with pytest.raises(InvalidStatus):
        connect(address, origin="http://evil.example")

    def launch(what, **headers):
        return json.loads(request(port, f"/analysis/launcher/{what}", "{}", **headers)[1])

    assert launch("state") == {"stage": "none", "folder": str(folder)}
    assert launch("state", Origin="http://evil.example") == {"problem": "This request came from another site."}
    assert request(port, "/analysis/launcher/__init__", "{}")[0].status == 404
    assert request(port, "/analysis/file/")[0].status == 404


SLEEPER = "import subprocess, sys; print(subprocess.Popen(['sleep', '60']).pid, flush=True); input(); input()"


@pytest.mark.skipif(os.name != "posix", reason="uses sleep and SIGKILL")
def test_nothing_is_left_when_the_server_is_killed():
    code = (
        f"import subprocess, sys; from qmm_server.notebooks import supervised; "
        f"p = supervised(sys.executable, '-c', {SLEEPER!r}, stdout=subprocess.PIPE); "
        "print(p.stdout.readline().decode(), flush=True); input()"
    )
    server = subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    started = int(server.stdout.readline())
    assert psutil.pid_exists(started)
    server.send_signal(signal.SIGKILL)
    server.wait()
    assert wait(lambda: not psutil.pid_exists(started), 15)


def test_packages_come_from_the_cache_first_and_problems_are_shown(folder):
    (folder / "one.py").write_text(NOTEBOOK.replace("marimo==0.26.1", "qmm-no-such-package"))
    notebook = Notebook(folder / "one.py", "run", "/analysis/classic", CACHED, ONLINE)
    try:
        assert wait(lambda: notebook.left == [] or notebook.stage() == "failed", 30)  # the second attempt
        assert wait(lambda: notebook.stage() == "failed", 60)
        assert "qmm-no-such-package" in notebook.said()
        page = app.waiting(notebook).body.decode()
        assert "did not start" in page and "qmm-no-such-package" in page and "http-equiv" not in page
        assert "http-equiv" in app.waiting(notebook).body.decode()  # the reader reloads, so it starts again
    finally:
        notebook.close()
    time.sleep(1)
    assert notebook.stage() == "failed" and notebook.process.poll() is not None  # and not after it is closed


def test_a_notebook_opens_saves_and_closes(serve, folder):
    file, launcher = folder / "one.py", Launcher("/analysis/file", str(folder))
    classic = SimpleNamespace(stage=lambda: "running", close=lambda: None)
    port = serve(app.make_app(launcher, classic))

    def reaches(stage, seconds):
        return wait(lambda: launcher.state()["stage"] == stage, seconds)

    def marimo(what, body):
        """As a program that changes the notebook on its page."""
        notebook = launcher.notebook
        host = next(host for host in discover_hosts() if host.url.startswith(f"http://127.0.0.1:{notebook.port}/"))
        (session,) = notebook.ask("/analysis/file/api/sessions")[1].values()
        path = f"{urlsplit(host.url).path}/notebooks/{session['notebook_id']}/{what}"
        headers = {"Authorization": f"Bearer {host.token}", "Idempotency_Key": token_urlsafe()}
        assert (
            request(notebook.port, path, json.dumps(body), Content_Type="application/json", **headers)[0].status == 200
        )

    launcher.open("one.py")
    assert reaches("loading", 90), launcher.state()
    started = psutil.Process(launcher.notebook.process.pid)
    with connect(f"ws://127.0.0.1:{port}/analysis/file/ws?session_id=s_page", max_size=None):  # as marimo's page does
        assert reaches("running", 60), launcher.state()
        family = [started, *started.children(recursive=True)]
        listening = [at.laddr.ip for each in family for at in each.net_connections() if at.status == psutil.CONN_LISTEN]
        assert set(listening) == {"127.0.0.1"}

        marimo("edits", {"changes": [{"kind": "create_cell", "cell": {"id": "new", "code": "y = 3"}}]})
        assert launcher.save()["name"] == "one.py"
        assert "y = 3" in file.read_text()

        page = request(port, "/analysis/file/")[1]
        token = re.search(r'"serverToken": "([^"]+)"', page)[1]
        elsewhere = json.dumps({"filename": str(folder.parent / "moved.py")})
        headers = {"Marimo_Server_Token": token, "Marimo_Session_Id": "s_page", "Content_Type": "application/json"}
        assert request(port, "/analysis/file/api/kernel/rename", elsewhere, **headers)[0].status == 200
        with pytest.raises(ValueError, match="moved.py is no longer in .* so it was not saved"):
            launcher.close()
        assert launcher.state()["stage"] == "running"
    assert launcher.close(anyway=True)["stage"] == "none"
    assert not [each for each in family if each.is_running() and each.status() != psutil.STATUS_ZOMBIE]
