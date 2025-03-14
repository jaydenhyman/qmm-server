# QMM Server

## Install package manager

Windows

```sh
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Mac and Linux

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Running server

Install Python, dependencies and run the server:

```sh
cd "path/to/qmm-server/folder"
uv python install 3.10
uv python pin 3.10
uv sync
uv run server
```

Open *Digraph Builder* sidebar and refresh window.

## Using Jupyter

Install Python, dependencies, Jupyter, create a kernel and run Jupyter Lab:

```sh
cd "path/to/qmm-server/folder"
uv python install 3.10
uv python pin 3.10
uv sync
uv run python -m ipykernel install --user --name qmm --display-name "QMM Environment"
uv run jupyter lab
```

When creating a new notebook, select the "QMM Environment" kernel.

## QMM deverlopment

Install Python, dependencies, Jupyter, create a kernel and run Jupyter Lab:

```sh
cd "path/to/qmm-server/folder"
uv python install 3.10
uv python pin 3.10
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

This project is licensed under the BSD 3-Clause License and is **free** and **open source**.

## Contact

Jayden Hyman - <j.hyman@uq.edu.au>
