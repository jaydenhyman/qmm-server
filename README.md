# QMM Server

A server to connect the [Digraph Builder](https://www.digraphbuilder.com) web app to the `qmm` Python package.

## Quick start

Run the server directly without cloning or installing anything:

```sh
uvx --from git+https://github.com/jaydenhyman/qmm-server qmm-server
```

With options:

```sh
uvx --from git+https://github.com/jaydenhyman/qmm-server qmm-server --port 3400 --host localhost
```

Then open [Digraph Builder](https://www.digraphbuilder.com), go to the Analysis panel in the sidebar, add the server URL (`http://localhost:3400`), and click Refresh.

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
uv run server
```

Open *Digraph Builder* sidebar and refresh window.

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
