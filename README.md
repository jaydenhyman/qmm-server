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
