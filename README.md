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

Install Python, dependencies and run the server:

```sh
cd "path/to/qmm-server/folder"
uv sync
uv run server.py
```

Open *Digraph Builder* sidebar and refresh window.

## Using Jupyter

Install Python, dependencies, Jupyter, create a kernel and run Jupyter Lab:

```sh
cd "path/to/qmm-server/folder"
uv sync
uv run jupyter lab
```

When running a notebook, ensure that the "QMM" kernel is selected.

## QMM development for experimental features

Install Python, dependencies, Jupyter, create a kernel and run Jupyter Lab:

```sh
cd "path/to/qmm-server/folder"
uv sync
uv pip install git+https://github.com/jaydenhyman/qmm.git@development
uv run python -m ipykernel install --user --name qmm --display-name "QMM Environment"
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
