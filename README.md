# QMM Server

A server to connect the [Digraph Builder](https://www.digraphbuilder.com) web app to the `qmm` Python package.

## Quick start

Install the `uv` package manager:

Windows

```sh
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Mac and Linux

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then run the server in your terminal using the following command:

```sh
uvx --python 3.12 --from git+https://github.com/jaydenhyman/qmm-server qmm-server
```

Then open [Digraph Builder](https://www.digraphbuilder.com), go to the Analysis panel in the sidebar, add a name and the server URL (`http://localhost:3400`), and click Refresh if necessary.

## Advanced setup

### Specify port and host

Run the following if you would like to specify a port (e.g. `http://localhost:3400`):

```sh
uvx --python 3.12 --from git+https://github.com/jaydenhyman/qmm-server qmm-server --port 3500 --host localhost
```

### Alternative: download and run

1. Download and extract the [latest zip from GitHub](https://github.com/jaydenhyman/qmm-server/archive/refs/heads/main.zip)
2. Open a terminal and navigate to the extracted folder:

```sh
cd path/to/qmm-server-main
uv sync
uv run qmm-server
```

Open *Digraph Builder* sidebar and refresh window.

### Dependency issues

Run the following if there are dependency issues:

```sh
uv sync --no-cache
```

### Deploying a remote server

Remote deployment for accessing the API remotely. Not needed if running locally.

#### Using Zappa on AWS

<https://github.com/zappa/Zappa>

Basic commands:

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
