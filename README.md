# QMM Server

Digraph Builder and its qualitative analysis sidebar on your own computer, with one command. The analyses come from the `qmm` Python package and run in a [marimo](https://marimo.io) notebook. You can also open, change and save notebooks of your own beside the canvas.

## Start

Install `uv`, which needs no administrator rights.

Windows

```sh
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Mac and Linux

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then run:

```sh
uvx --from git+https://github.com/jaydenhyman/qmm-server@marimo-sidebar qmm-server
```

Your browser opens the analysis sidebar. Save a model in Digraph Builder, and open it with **Open model**.

The first start takes about a minute, because it downloads Python and the packages. The sidebar can then show only an hourglass for half a minute while your computer checks them. Later starts take a few seconds. Press Ctrl+C in the terminal to stop.

From version 0.2.0 on PyPI, the command is `uvx qmm-server`, and Digraph Builder opens with the sidebar beside the canvas.

### Options

| Option | What it does |
| --- | --- |
| `--folder PATH` | The folder of your notebooks. Otherwise it is the one you chose last. |
| `--port NUMBER` | The port. Without it, the server uses 3400 or the next free one. |
| `--host 0.0.0.0` | Lets other computers on your network see the sidebar. Otherwise only your computer can. |
| `--no-browser` | Doesn't open the browser. |

### Notebooks

With Digraph Builder, the Analysis tab has buttons to open, save and close a notebook. The first time, choose a folder. The server reads and writes notebooks only in that folder.

- **Open** starts a notebook beside the canvas. Press the yellow Run button to run it. `uv` installs the packages that the notebook lists, apart from your other Python packages.
- **Save** writes your changes to the file. With the QMM analysis showing, it saves a copy for you to change.
- **Close** saves the notebook, stops it and returns to the QMM analysis.

Open only notebooks that you trust. The folder limits the server, but the code in a notebook can do anything that you can do on your computer.

These buttons work only in a browser on the computer that runs the server. Other computers can use the QMM analysis.

### Without an internet connection

After the first start, the server works without an internet connection. If `uvx` itself reports a network error, add `--offline`:

```sh
uvx --offline --from git+https://github.com/jaydenhyman/qmm-server@marimo-sidebar qmm-server
```

A notebook of your own needs a connection the first time it opens, and again if you add packages to it.

To install the command permanently, so that it never looks for a newer version:

```sh
uv tool install git+https://github.com/jaydenhyman/qmm-server@marimo-sidebar
```

Then start it with `qmm-server`.

## The sidebar by itself

`qmm_server/sidebar.py` is the whole sidebar in one notebook. It runs without the server:

```sh
uvx marimo run --sandbox --trusted https://raw.githubusercontent.com/jaydenhyman/qmm-server/marimo-sidebar/qmm_server/sidebar.py
```

With `--trusted`, marimo runs the notebook from GitHub without first offering to put it in a Docker container. To read or change the analyses, download the file and open it in the editor:

```sh
uvx marimo edit --sandbox sidebar.py
```

- [What matches the original sidebar and what differs](docs/classic-sidebar-spec.md)
- [Why it is built this way](docs/classic-sidebar-marimo-plan.md)

## Work on this repository

Start the server from the code in this folder:

```sh
uv run qmm-server
```

Digraph Builder isn't in this repository. To include it, build it and copy the result to `qmm_server/builder`. Git ignores that folder, but `uv build --wheel` puts it in the package:

```sh
cp -R path/to/digraph-builder/build qmm_server/builder
uv build --wheel
```

Test the server:

```sh
uv run --with pytest pytest tests/test_server.py
```

The command to compare the sidebar with the original server is at the top of `tests/test_parity.py`.

## The web API

The original sidebar gets its results from a web API, `server.py`. Download this repository to run it. It needs Python 3.13 or earlier:

```sh
cd "path/to/qmm-server/folder" && uv run --python 3.12 --extra api server.py
```

In Digraph Builder (`https://www.digraphbuilder.com`), open the analysis tab in the sidebar, add a server name (for example, "QMM") with the URL `http://localhost:3400` and press refresh.

## Using Jupyter

```sh
cd "path/to/qmm-server/folder" && uv run --extra api --with jupyterlab jupyter lab
```

With the experimental features of `qmm`:

```sh
cd "path/to/qmm-server/folder" && uv run --extra api --with jupyterlab --with git+https://github.com/jaydenhyman/qmm.git@development jupyter lab
```

## Dependency issues

Run the following if there are dependency issues:

```sh
uv sync --no-cache --python 3.12 --extra api
```

## Deploying a remote server

Remote deployment for accessing the API remotely. Not needed if running locally.

### Using Zappa on AWS

<https://github.com/zappa/Zappa>

#### Basic commands

```sh
# Install the web API and Zappa
uv sync --python 3.12 --extra api --extra dev
source .venv/bin/activate

# Setup and Deploy
zappa init
zappa deploy dev

# Monitoring
zappa status
zappa tail dev

# Update
zappa update dev
```

## Licensing

This project is licensed under the GNU General Public Licence v3 (GPLv3) and is **free** and **open source**.

## Contact

Jayden Hyman - <j.hyman@uq.edu.au>
