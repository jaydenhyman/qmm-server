"""Digraph Builder with the QMM analysis sidebar, on this computer."""

import argparse
import html
import os
import shutil
import signal
import socket
import sys
import threading
import time
import webbrowser
from contextlib import asynccontextmanager, suppress
from ipaddress import ip_address
from pathlib import Path
from urllib.parse import urlsplit

import uvicorn
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers
from starlette.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.websockets import WebSocket

from .notebooks import CACHED, CLASSIC, ONLINE, Launcher, Notebook
from .proxy import HOST, forward

PORT = 3400
HERE = Path(__file__).parent
BUILDER = HERE / "builder"  # a build of Digraph Builder, which the package contains and this repository does not
CLASSIC_PATH, FILE_PATH, LAUNCHER_PATH = "/analysis/classic", "/analysis/file", "/analysis/launcher"
ELSEWHERE = "Notebooks open only on the computer that runs qmm-server, because a notebook can run any code."
WAITING = """<!doctype html><html lang="en"><meta charset="utf-8"><title>QMM analysis</title>{refresh}
<style>body {{ font: 1rem/1.5 Roboto, Helvetica, Arial, sans-serif; margin: 1.5rem; color: rgba(0, 0, 0, .87) }}
pre {{ font-size: .75rem; white-space: pre-wrap; overflow-wrap: anywhere; color: rgba(0, 0, 0, .6) }}</style>
<div role="status"><p>{words}</p></div><pre>{said}</pre></html>"""


class Files(StaticFiles):
    """Files that the browser checks for a newer copy each time, so an update shows at once."""

    def file_response(self, *args, **options):
        response = super().file_response(*args, **options)
        response.headers["Cache-Control"] = "no-cache"
        return response


def is_address(name):
    try:
        return bool(ip_address(name))
    except ValueError:
        return False


def refusal(scope):
    """Why a request gets no answer, or nothing when it may have one.

    Another site can send requests here through the reader's browser, and can give itself a name that leads here. So a
    page must come from this server, by a name that only leads here. Notebooks run code, so they answer this computer only.
    """
    headers = Headers(scope=scope)
    host, origin = headers.get("host", ""), headers.get("origin")
    name = urlsplit(f"//{host}").hostname or ""
    if not (name in ("localhost", socket.gethostname().lower()) or is_address(name)):
        return "Open this server by its number, such as http://127.0.0.1."
    if origin is not None and urlsplit(origin).netloc != host:
        return "This request came from another site."
    here = is_address(scope["client"][0]) and ip_address(scope["client"][0]).is_loopback
    here = here and (name == "localhost" or is_address(name) and ip_address(name).is_loopback)
    if scope["path"].startswith((FILE_PATH, LAUNCHER_PATH)) and not here:
        return ELSEWHERE
    return None


def waiting(notebook):
    """What the sidebar shows until a notebook runs. It tries again when the reader reloads a page with a problem."""
    with notebook.changing:
        stage = notebook.stage()
        if stage == "stopped" or (stage == "failed" and notebook.seen):
            notebook.start()
            stage = "starting"
    said = html.escape(notebook.said())
    if stage == "failed":
        notebook.seen = True
        words = (
            "The analysis sidebar did not start. The first start needs the internet, to download its packages. "
            "Reload this page to try again."
        )
        return HTMLResponse(WAITING.format(refresh="", words=words, said=said), 503)
    words = "Starting the analysis sidebar. The first start takes about a minute, because it downloads its packages."
    refresh = '<meta http-equiv="refresh" content="1">'
    return HTMLResponse(WAITING.format(refresh=refresh, words=words, said=said.split("\n")[-1]), 503)


def make_app(launcher, classic):
    """The Builder at /, and the notebooks under /analysis/. All of it has one address, so the browser blocks nothing."""

    async def notebooks(request):
        return JSONResponse([{"id": "classic", "title": "QMM analysis", "url": f"{CLASSIC_PATH}/"}])

    async def launch(request):
        function = request.path_params["function"]
        if function not in ("state", "files", "choose", "cancel", "open", "save", "close"):
            return PlainTextResponse("Not found", 404)
        try:
            return JSONResponse(await run_in_threadpool(getattr(launcher, function), **await request.json()))
        except ValueError as problem:  # a sentence for the reader
            return JSONResponse({"problem": str(problem)})

    async def no_worker(request):
        # The Builder's service worker would answer every page on this address with the Builder, the notebook included.
        # This one replaces it, removes itself and intercepts nothing.
        script = (
            "self.addEventListener('install', () => self.skipWaiting());\n"
            "self.addEventListener('activate', () => self.registration.unregister());\n"
        )
        return Response(script, media_type="text/javascript", headers={"Cache-Control": "no-store"})

    @asynccontextmanager
    async def lifespan(app):
        yield
        launcher.cancel()
        try:
            await run_in_threadpool(launcher.close)
        except ValueError as problem:
            print(problem, file=sys.stderr)
            await run_in_threadpool(launcher.close, True)
        await run_in_threadpool(classic.close)

    site = Starlette(
        lifespan=lifespan,
        routes=[
            Route("/analysis/notebooks.json", notebooks),
            Route(LAUNCHER_PATH + "/{function}", launch, methods=["POST"]),
            Mount("/analysis/libraries", Files(directory=HERE / "libraries")),
            Route("/service-worker.js", no_worker),
            Mount("/", Files(directory=BUILDER, html=True))
            if (BUILDER / "index.html").is_file()
            else Route("/", lambda request: RedirectResponse(f"{CLASSIC_PATH}/")),
        ],
    )

    async def app(scope, receive, send):
        if scope["type"] == "lifespan":
            return await site(scope, receive, send)
        page = scope["type"] == "http"
        refused = refusal(scope)
        if refused:
            if not page:
                return await WebSocket(scope, receive, send).close(1008)
            return await JSONResponse({"problem": refused}, 403)(scope, receive, send)

        async def unframed(message):  # another site must not put these pages in a frame and lead clicks to them
            if message["type"] == "http.response.start" and is_loopback_name(scope):
                message["headers"] = [*message["headers"], (b"content-security-policy", b"frame-ancestors 'self'")]
            await send(message)

        for path, notebook in ((CLASSIC_PATH, classic), (FILE_PATH, launcher.notebook)):
            if scope["path"] == path:
                return await RedirectResponse(f"{path}/")(scope, receive, send)
            if scope["path"].startswith(f"{path}/"):
                if notebook is None:
                    return await PlainTextResponse("No notebook is open.", 404)(scope, receive, send)
                if page and scope["path"] == f"{path}/":
                    stage = await run_in_threadpool(notebook.stage)
                    if stage not in ("running", "loading"):
                        return await (await run_in_threadpool(waiting, notebook))(scope, receive, unframed)
                try:
                    return await forward(scope, receive, unframed, notebook.port, notebook.token)
                except OSError:
                    return await PlainTextResponse("The notebook does not answer.", 502)(scope, receive, send)
        return await site(scope, receive, unframed)

    return app


def is_loopback_name(scope):
    name = urlsplit("//" + Headers(scope=scope).get("host", "")).hostname or ""
    return name == "localhost" or is_address(name) and ip_address(name).is_loopback


def listen(host, port=None):
    """A socket on the port, or without one on the first free port from the usual one, so that the address seldom changes."""
    problem = None
    for candidate in [port] if port else [*range(PORT, PORT + 20), 0]:
        taken = False
        for name in (HOST, "::1"):  # another program can have the port on an address that this one does not ask for
            with suppress(OSError), socket.create_connection((name, candidate), 0.3):
                taken = True
        if not taken:
            try:
                return socket.create_server(
                    (host, candidate), family=socket.AF_INET6 if ":" in host else socket.AF_INET
                )
            except OSError as error:
                problem = error
    if problem:
        sys.exit(f"qmm-server could not listen on {host}: {problem.strerror}.")
    sys.exit(f"Port {port} is in use. Choose another one, or leave --port out to get a free one.")


def report(notebook, server):
    """Say in the terminal when the sidebar is ready, or why it is not."""
    while (stage := notebook.stage()) == "starting":
        time.sleep(0.5)
    if server.should_exit:
        return
    if stage == "running":
        print("The analysis sidebar is ready.", flush=True)
    elif stage == "failed":
        print(
            f"{notebook.said()}\n\nThe analysis sidebar did not start. The first start needs the internet.", flush=True
        )


def main():
    parser = argparse.ArgumentParser(prog="qmm-server", description=__doc__)
    parser.add_argument("--folder", help="the folder of your notebooks (default: the one you chose last)")
    parser.add_argument(
        "--host", default=HOST, help="0.0.0.0 lets other computers see the sidebar (default: %(default)s)"
    )
    parser.add_argument("--port", type=int, help=f"default: {PORT}, or the next free one")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    options = parser.parse_args()
    if not (os.environ.get("UV") or shutil.which("uv")):
        sys.exit(
            "qmm-server needs uv to run notebooks. Install it from https://docs.astral.sh/uv, then open a new terminal."
        )
    try:
        launcher = Launcher(FILE_PATH, options.folder)
    except ValueError as problem:
        sys.exit(str(problem))

    with listen(options.host, options.port) as server_socket:
        port = server_socket.getsockname()[1]
        url = f"http://localhost:{port}/"
        if (BUILDER / "index.html").is_file():
            url += "?notebook=classic"
        else:
            print("This copy of qmm-server has no Digraph Builder in it, so it shows the analysis sidebar alone.")
        os.environ["QMM_LIBRARIES"] = "/analysis/libraries"  # the sidebar's page then needs no internet
        classic = Notebook(CLASSIC, "run", CLASSIC_PATH, CACHED, ONLINE)
        config = uvicorn.Config(
            make_app(launcher, classic), log_level="warning", access_log=False, timeout_graceful_shutdown=3
        )
        server = uvicorn.Server(config)
        threading.Thread(target=report, args=(classic, server), daemon=True).start()
        if hasattr(signal, "SIGHUP"):  # the terminal window closes
            signal.signal(signal.SIGHUP, server.handle_exit)
        print(f"Digraph Builder with QMM analysis: {url}\nPress Ctrl+C to stop.", flush=True)
        if not options.no_browser:
            webbrowser.open(url)
        with suppress(KeyboardInterrupt):
            server.run(sockets=[server_socket])
