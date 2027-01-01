"""Pass a request on to a notebook that marimo runs on a port of its own, so that the browser sees one address."""

import asyncio
from http.client import HTTPConnection

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import StreamingResponse
from starlette.websockets import WebSocket
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

HOST = "127.0.0.1"
OURS = {b"host", b"origin", b"authorization", b"connection"}  # checked here, or different for marimo
THEIRS = {"transfer-encoding", "connection", "date", "server"}


async def forward(scope, receive, send, port, token):
    """Pass on a page or a websocket. Only this server knows the token, so marimo answers nobody else."""
    target = scope["raw_path"].decode("latin-1")
    if scope["query_string"]:
        target += "?" + scope["query_string"].decode("latin-1")
    headers = [(name, value) for name, value in scope["headers"] if name not in OURS]
    headers.append((b"authorization", f"Bearer {token}".encode()))
    if scope["type"] == "websocket":
        await _websocket(WebSocket(scope, receive, send), f"ws://{HOST}:{port}{target}", headers)
    else:
        await _page(scope, receive, send, port, target, headers)


async def _page(scope, receive, send, port, target, headers):
    body = await Request(scope, receive).body()

    def ask():
        connection = HTTPConnection(HOST, port)  # no time limit, because a calculation can take long
        connection.putrequest(scope["method"], target, skip_accept_encoding=True)
        for name, value in headers:
            connection.putheader(name, value)
        connection.endheaders(body)
        return connection.getresponse()

    answer = await run_in_threadpool(ask)
    response = StreamingResponse(iter(lambda: answer.read1(65536), b""), answer.status)
    response.raw_headers = [
        (name.lower().encode("latin-1"), value.encode("latin-1"))
        for name, value in answer.getheaders()
        if name.lower() not in THEIRS
    ]
    await response(scope, receive, send)


async def _websocket(browser, url, headers):
    passed = [(name.decode("latin-1"), value.decode("latin-1")) for name, value in headers]
    passed = [(name, value) for name, value in passed if name in ("authorization", "cookie")]
    try:
        # A message can be a large figure, so it has no size limit. A proxy of the network must not see this address.
        marimo = await connect(url, additional_headers=passed, max_size=None, proxy=None)
    except (OSError, WebSocketException):
        await browser.close(1011)
        return

    async def to_marimo():
        while (message := await browser.receive())["type"] != "websocket.disconnect":
            text = message.get("text")
            await marimo.send(message["bytes"] if text is None else text)

    async def to_browser():
        async for message in marimo:
            await (browser.send_text if isinstance(message, str) else browser.send_bytes)(message)

    async with marimo:
        await browser.accept()
        ways = [asyncio.create_task(to_marimo()), asyncio.create_task(to_browser())]
        finished, other = await asyncio.wait(ways, return_when=asyncio.FIRST_COMPLETED)
        for way in other:
            way.cancel()
        await asyncio.gather(*ways, return_exceptions=True)
        if ways[1] in finished and ways[0] not in finished:  # marimo's page reads why marimo closed it
            code = marimo.close_code
            await browser.close(1011 if code in (None, 1005, 1006, 1015) else code, marimo.close_reason)
