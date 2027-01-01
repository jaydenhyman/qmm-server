# QMM Server

A server to connect the Digraph Builder web app to the `qmm` Python package. An example Jupyter notebook is also included to document model analyses. Copy this repository to a local folder and follow the steps below.

## Install `uv` package manager

Windows

```sh
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Mac and Linux

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Run server

Direct from GitHub:

```sh
uvx --from git+https://github.com/jaydenhyman/qmm-server server
```

Or from the development branch:

```sh
uvx --from git+https://github.com/jaydenhyman/qmm-server@development server
```

Or download and run locally:

1) Go to <https://github.com/jaydenhyman/qmm-server>
2) Click **Code**, then **Download ZIP**
3) Unzip it and copy the folder path for the steps below

```sh
cd "path/to/qmm-server/folder" && uv run server
```

In Digraph Builder (`https://www.digraphbuilder.com`), open the analysis tab in the sidebar, add a server name (for example, "QMM") with the URL `http://localhost:3400` and press refresh.

## Analysis sidebar without a server

`sidebar.py` is the analysis sidebar as one [marimo](https://marimo.io) notebook. It shows the same analyses and results as the original sidebar, with no server to set up. Install `uv` as above, then run:

```sh
uvx marimo run --sandbox --trusted https://raw.githubusercontent.com/jaydenhyman/qmm-server/marimo-sidebar/sidebar.py
```

With `--trusted`, marimo runs the notebook from GitHub without first offering to put it in a Docker container. The first start takes about a minute, because it downloads Python and the packages. Your browser then opens the sidebar. Save a model in Digraph Builder, and open it with **Open model**.

To read or change the analyses, download `sidebar.py` and open it in the editor. Press the yellow Run button to start it:

```sh
uvx marimo edit --sandbox sidebar.py
```

### Beside the canvas

This needs a version of Digraph Builder whose Analysis tab shows notebooks. Start the notebook on a fixed port:

```sh
uvx marimo run --sandbox sidebar.py --headless --port 2788
```

Then choose **Notebook at a URL…** in the Analysis tab and enter `http://localhost:2788`.

To start a build of Digraph Builder and the sidebar together:

```sh
python3 scripts/view.py path/to/digraph-builder/build
```

Open `http://localhost:4288/?notebook=classic`. Other computers on your network can open it too, with your computer's address in place of `localhost`. Use `--port` and `--notebook-port` to change the ports.

### Notes

- [What matches the original and what differs](docs/classic-sidebar-spec.md)
- [Why it is one notebook](docs/classic-sidebar-marimo-plan.md)

The command to compare the notebook with the original server is at the top of `tests/test_parity.py`.

## Using Jupyter

Install Python, dependencies, Jupyter, create a kernel and run Jupyter Lab:

```sh
cd "path/to/qmm-server/folder" && uv sync && uv run jupyter lab
```

When running a notebook, ensure that the "QMM" kernel is selected.

## QMM development for experimental features

Install Python, dependencies, Jupyter, create a kernel and run Jupyter Lab:

```sh
cd "path/to/qmm-server/folder" && uv sync && uv pip install git+https://github.com/jaydenhyman/qmm.git@development
uv run jupyter lab
```

When creating a new notebook, select the "QMM Environment" kernel.

## Dependency issues

Run the following if there are dependency issues:

```sh
uv sync --no-cache
```

## Deploying a remote server

Remote deployment for accessing the API remotely. Not needed if running locally.

### Using Zappa on AWS

<https://github.com/zappa/Zappa>

#### Basic commands

```sh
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
