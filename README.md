# QMM Server

## Getting Started

Install UV package manager:

Windows

```sh
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Mac and Linux

```
# Linux/macOS
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```{python}
uv python install 3.10
uv python pin 3.10
```

Run the server:

```sh
cd "C:\Users\uqjhyman\Documents\qmm-server"
uv sync
uv run qmm
```

## Deploying a remove server

Remote deployment for accessing the API remotely. Not needed if running locally.

### Using Zappa on AWS

<https://github.com/zappa/Zappa>

#### Basic Commands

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
