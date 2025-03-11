# QMM Server

## Getting started

Install uv package manager:

Windows

```sh
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Mac and Linux

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Install Python:

Run the server:

```sh
cd "path/to/qmm-server/folder"
uv python install 3.10
uv python pin 3.10
uv sync
uv run qmm
```

If there are dependency issues, run::

```sh
cd "C:\Users\uqjhyman\Documents\qmm-server"
uv python install 3.10
uv python pin 3.10
uv sync --no-cache
uv run qmm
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