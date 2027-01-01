# Moving the classic analysis sidebar to marimo

## Recommendation

Use one marimo notebook, `sidebar.py`, that lists its own packages. It replaces the server and the original sidebar page. A colleague installs `uv` and runs one command:

```sh
uvx marimo run --sandbox sidebar.py
```

It's one file to send, it pins the exact versions behind the original results, and anyone can read or change an analysis in it with `marimo edit`.

## Options

| Option | For | Against |
| --- | --- | --- |
| **One notebook with its own packages** | One file and one command. Exact versions of Python, qmm-core and NumPy. The calculations are in view and can be edited. No address to type in. | Each person needs `uv` and a first download, about a minute. Each person runs their own copy unless one is hosted. |
| **qmm-server serves the notebook in place of its endpoints** | Keeps the command colleagues already know. One install for both. | The same notebook with a package around it. Each change needs a release on PyPI, and the notebook is harder to open and edit. |
| **marimo in the browser (WASM)** | Nothing to install, only a link. | Doesn't work with this version of qmm-core, which needs NumPy 1 and numba. The browser version of Python has NumPy 2 and no numba. |
| **Notebook that calls a small API** | Smallest change to the server. | Two programs to run, and the notebook hides the calculations, which is the reason to move. |

The browser option becomes worthwhile once qmm-core runs without numba and with NumPy 2. The notebook would then need little change.

## How it works

- The calculations are in the notebook, one cell for each group of sections. Each section states its title, description, calculation and settings together.
- The page in the sidebar uses the same versions of React, MUI, MathJax and Bulma as the original, so it looks the same. marimo's own accordions and tables would look different.
- Digraph Builder shows the notebook in its Analysis tab and sends the model when the notebook asks. The notebook asks at each calculation, as the original did.
- marimo serves everyone who opens it from one Python process. The notebook gives each calculation its own random numbers, so people don't change each other's simulations.

## How colleagues open it

1. **With a saved model, today.** Run the command, save a model from Digraph Builder, and open it with **Open model**. This works with the public Digraph Builder.
2. **Beside the canvas.** Needs a version of Digraph Builder whose Analysis tab shows notebooks. The public site doesn't have this yet.
3. **Hosted.** Run the notebook on a server and list it in Digraph Builder, so that colleagues install nothing. It needs limits first: a model that can never be stable keeps a simulation running until the notebook stops.

Option 2 is the closest match to what colleagues have now. Publishing the newer Digraph Builder is the one step that remains for it.
