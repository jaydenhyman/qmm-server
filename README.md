# QMM Server

## Dependencies

- Python (install from https://www.python.org/downloads/). Compatible with python versions 3.9+.

First, install the QMM package:

```sh
cd path/to/qmm
pip install -e .
```

## Setup

Then set up the server:

For Windows:

```sh
cd C:\Users\uqjhyman\Documents\dgb-server
pip install virtualenv
virtualenv venv
venv\Scripts\activate
pip install -r requirements.txt
```

For MacOS/Linux:

```sh
cd "path_to_folder"
pip install virtualenv
virtualenv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Run

```sh
python3 qmm_api.py
```

## Development

```sh
pip install -r requirements-dev.txt
```

Or, for more options (not necessary):

```sh
export FLASK_APP=qmm_api.py
export FLASK_ENV=development  # Optional, for enabling debug mode
flask run
```

## Deployment

Remote deployment. For accessing the API remotely. This is not needed if running the API locally.

### Using Zappa on AWS

https://github.com/zappa/Zappa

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
