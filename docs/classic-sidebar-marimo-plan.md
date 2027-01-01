# Moving the classic analysis sidebar to marimo

## Decision

Everything starts with one command on the person's own computer:

```sh
uvx qmm-server
```

It serves a built copy of Digraph Builder and the analysis notebook from the same local address, then opens the browser. The notebook that opens is the classic sidebar, with the same controls, look and numbers.

<https://www.digraphbuilder.com> stays the public place to draw models. When its Analysis tab finds no local server, it tells people to run `uvx qmm-server`.

## Why one local command

- **Browsers don't get in the way.** A public https page that talks to a server on your computer runs into rules about cross-site requests, private networks, mixed content and frames. They differ between browsers and keep changing. With one local address, none of them apply.
- **It works on locked-down computers.** `uv` installs without administrator rights. The first start downloads everything, and later starts work without an internet connection.
- **People can change the analysis.** They can open, save and close notebooks beside the canvas, and each notebook lists its own packages.
- **Results stay the same.** The classic notebook pins the exact versions behind the original results. They are installed separately from the server's own packages.

## Options that were not chosen

| Option | Why not |
| --- | --- |
| The notebook by itself, with `uvx marimo run` | Still works, but has no canvas beside it. To connect it to the public Digraph Builder brings the browser rules back. |
| The notebook in the browser (WASM) | This version of qmm-core needs NumPy 1 and numba. The browser version of Python has NumPy 2 and no numba. |
| A notebook that calls the old web API | Two programs to run, and the notebook hides the calculations. |
| One shared server on the internet | Needs limits on what a model can use first, and can't let people run their own notebooks safely. |

## How it works

- `qmm_server/app.py` serves Digraph Builder and passes requests on to marimo. Each notebook is a marimo process of its own, with its own packages, and only the server has the password to it.
- `qmm_server/sidebar.py` is the classic sidebar: one cell for each group of sections, with the calculation in view. Its page uses the same versions of React, MUI, MathJax and Bulma as the original. Copies of them are in `qmm_server/libraries`, so that no internet connection is needed.
- Digraph Builder sends the model when the notebook asks, at each calculation, as the original did.
- The server listens only on `127.0.0.1` unless `--host` says otherwise. It uses port 3400, or the next free one.
- It reads and writes notebooks only in the folder that the person chose. It refuses links that lead out of the folder, and never saves a copy over a file that is already there.
- A notebook can run any code, so the buttons to open, save and close work only in a browser on the same computer. Requests from other websites are refused.
- When the server stops, it saves the open notebook and stops marimo with everything it started.

## Before people can use it

1. **Decide whether the built Digraph Builder can be published.** Its repository is private and has no licence, and a package on PyPI is public. Until that is settled, the build stays out of this repository. The release workflow stops if the build is missing, so a release needs a way to get it.
2. **Claim the name `qmm-server` on PyPI.** It is free today. Until the first release, the command in the message on the public site doesn't work, and someone else could take the name.
3. **Publish the new Digraph Builder after that release.** The Analysis tab with the new buttons and the message is on a local branch of its repository.
4. **Keep the old web API until the public site has changed.** The site's current Analysis tab uses it. `server.py` is still here, but the `qmm-server` command no longer starts it.
5. **Choose the licence.** This branch comes from `development`, which has GPLv3. `main` has BSD.
