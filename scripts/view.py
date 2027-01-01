"""Serve the sidebar inside a build of Digraph Builder on this computer.

    python scripts/view.py path/to/digraph-builder/build

The build must be of a version whose Analysis tab shows notebooks. Other computers on the network can open it too.
"""

import argparse
import json
import signal
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

NOTEBOOK = Path(__file__).resolve().parents[1] / "sidebar.py"


class Builder(SimpleHTTPRequestHandler):
    """Digraph Builder's files, and the list of notebooks its Analysis tab reads."""

    def __init__(self, *args, notebook_port, **options):
        # The Builder reads ":2788/" as a port on the host it was opened from.
        self.notebooks = [{"id": "classic", "title": "QMM analysis", "url": f":{notebook_port}/"}]
        super().__init__(*args, **options)

    def do_GET(self):
        if self.path != "/analysis/notebooks.json":
            return super().do_GET()
        body = json.dumps(self.notebooks).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("build", type=Path, help="Digraph Builder's build folder")
parser.add_argument("--port", type=int, default=4288, help="Digraph Builder's port")
parser.add_argument("--notebook-port", type=int, default=2788, help="the sidebar's port")
options = parser.parse_args()
if not (options.build / "index.html").is_file():
    parser.error(f"{options.build} is not a build of Digraph Builder")

site = partial(Builder, directory=options.build, notebook_port=options.notebook_port)
try:
    server = ThreadingHTTPServer(("0.0.0.0", options.port), site)
except OSError:
    parser.error(f"port {options.port} is in use, perhaps by a sidebar that is already running")
command = ["uvx", "marimo", "run", "--sandbox", NOTEBOOK, "--headless", "--host", "0.0.0.0"]
notebook = subprocess.Popen([*command, "--port", str(options.notebook_port)])
signal.signal(signal.SIGTERM, lambda *_: sys.exit())  # so that stopping this also stops the notebook
print(f"Digraph Builder with the sidebar: http://localhost:{options.port}/?notebook=classic", flush=True)
try:
    server.serve_forever()
except KeyboardInterrupt:
    pass
finally:
    notebook.terminate()
