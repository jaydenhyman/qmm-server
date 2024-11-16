# QMM Server

## Option 1: Fast setup with uv (Recommended)

First, install Python 3.9 or higher using uv:

```sh
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
uv python install 3.10
uv python pin 3.10
```

Then set up the project:

```sh
cd "path/to/qmm-server/folder"
```

```sh
uv venv
.venv\Scripts\activate
uv pip install -r requirements.txt
```

```sh
uv run python qmm_api.py
```

```sh
uv pip list          # List installed packages
uv pip freeze        # Export dependencies
uv pip tree          # View dependency tree
uv pip check         # Verify dependencies are compatible
```

For development options:

```sh
export FLASK_APP=qmm_api.py
export FLASK_ENV=development  # Optional, for enabling debug mode
flask run
```

## Development

```sh
pip install -r requirements-dev.txt
```

## Deployment

Remote deployment. For accessing the API remotely. This is not needed if running the API locally.

### Using Zappa on AWS

<https://github.com/zappa/Zappa>

#### Setup

```sh
cd server/
virtualenv venv
source venv/bin/activate
pip install -r requirements.txt
pip install werkzeug # got some local errors without it, should be part of Flask
zappa init
zappa deploy dev
```

#### Status

```sh
zappa status
```

#### Log

```sh
zappa tail dev
```

#### Update

```sh
zappa update dev
```

#### Keep warm (scheduling)

By default Zappa (v0.59.0) schedules the app to "keep warm" every 4 minutes. You can unschedule this to save 10k calls per month, but you'll have a 1-2 minute cold start when the API is called.

```sh
zappa unschedule dev
```

To resume

```sh
zappa schedule dev
# Calling schedule for stage dev..
# Scheduling..
# Scheduled server-dev-zappa-keep-warm-handler.keep_warm_callback with expression rate(4 minutes)!
```

#### Notes

1. Ensure you're in a virtual env. It should say "(SOMEENV) SOMEUSER:~/SOMEPATH" in the console.
2. Ensure you're using python3.9+ `python3 -m venv env2`
3. Ensure all dependencies have been installed (in the virtual environment!) `pip install -r requirements.txt`
4. I installed `werkzeug` manually with `pip install werkzeug` but maybe it should be in reqs
5. You may have to add `"slim_handler": true` to `zappa_settings.json`
6. Had to use `import os` and `os.environ['MPLCONFIGDIR'] = '/tmp'` to fix Matplotlib.
   You can set ENV vars in Lambda config as well.
