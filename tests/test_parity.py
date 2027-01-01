"""The notebook gives the same sections and results as the original server, qmm-server 0.1.6.

Run from the repository root:

    uv run --no-project --python 3.12 --with-requirements qmm_server/sidebar.py --with pytest-xdist --with "werkzeug<3.1" \
      --with "qmm-server @ https://github.com/jaydenhyman/qmm-server/archive/788ccf506b69bdf96314aea4176a77ae41fa012d.zip" pytest tests/test_parity.py -n 6
"""

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from qmm.core import stability

sys.path.append(str(Path(__file__).parents[1]))
from qmm_server import sidebar

_, NOTEBOOK = sidebar.app.run()

# The original runs in a process of its own. -P keeps it from importing this repository's server.py instead.
# The seed is for its stability simulation, which has none.
ORIGINAL = subprocess.Popen(
    [
        sys.executable,
        "-P",
        "-c",
        """
import json, sys
import numpy, server
client = server.app.test_client()
for line in sys.stdin:
    numpy.random.seed(1)
    path, body = json.loads(line)
    reply = client.post(path, json=body) if body else client.get(path)
    print(json.dumps([reply.status_code, reply.headers["Content-Type"], reply.text]), flush=True)
""",
    ],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.DEVNULL,
    text=True,
)


def original(path, body=None):
    print(json.dumps([path, body]), file=ORIGINAL.stdin, flush=True)
    return json.loads(ORIGINAL.stdout.readline())


def model(links, *more_nodes):
    """A model as Digraph Builder saves it, from links such as "A>B -A" where "-" marks a negative link."""
    edges = []
    for number, link in enumerate(links.split()):
        source, target = re.fullmatch(r"-?(.+)>(.+)", link).groups()
        arrow = {"to": {"type": "circle" if link.startswith("-") else "triangle"}}
        edges.append({"id": number, "from": source, "to": target, "arrows": arrow})
    ids = dict.fromkeys([end for edge in edges for end in (edge["from"], edge["to"])] + list(more_nodes))
    return {"nodes": [{"id": node, "label": f"Node {node}", "shape": "dot"} for node in ids], "edges": edges}


SNOWSHOE = model("-V>V V>H V>P -H>V H>P -P>H -P>P")
FISHERY = model("-1>1 -2>2 -3>3 2>1 -1>2 3>2 -2>3 1>4 -4>1 2>5 -5>2 -4>4 -5>5")
MESOCOSM = model(
    "-P>P P>A1 P>A2 P>AP -A1>P -A2>P -AP>P -A1>A1 -A2>A2 -AP>AP A1>H1 -H1>A1 A2>H2 -H2>A2 AP>H1 -H1>AP"
    " H1>C1 -C1>H1 H2>C2 -C2>H2 -H2>H2 -C1>C1 -C2>C2"
)
MODELS = {
    "snowshoe hare": SNOWSHOE,
    "fishery": FISHERY,
    "unstable pair": model("A>A A>B B>A"),
    "no self effects": model("A>B -B>A"),
    "single variable": model("-A>A"),
    "unlinked node": model("-A>A A>B -B>A -B>B", "Z"),
    "input node": model("I>A -A>A A>B -B>A -B>B"),
    "odd names": model("-A&<i>A&<i A&<i>LONG -LONG>A&<i".replace("LONG", "a_name_that_pandas_would_cut_short_" * 2)),
    "empty": {"nodes": [], "edges": []},
}
NEVER_STABLE = [MODELS["unstable pair"], MODELS["no self effects"]]
SECTIONS = [entry for entry in NOTEBOOK["sections"] if entry["run"]]


def check(name, graph, **changes):
    entry = next(entry for entry in SECTIONS if entry["name"] == name)
    settings = {setting["key"]: setting["value"] for setting in entry["settings"]} | changes
    status, original_kind, text = original(f"/{name}", {"graph": graph, **settings})
    stability.np.random.seed(1)
    kind, result = NOTEBOOK["respond"](name, graph, settings)
    assert kind == original_kind
    if status == 500:
        assert result == "Internal Server Error"
    elif kind == "application/json":
        assert result == json.loads(text)
    elif kind == "text/html":
        assert result == re.search("<table.*</table>", text, re.DOTALL)[0]
    else:
        assert result == text
    return status, kind


def test_sections_match():
    endpoints = [entry for entry in json.loads(original("/endpoints")[2])["endpoints"] if "POST" in entry["methods"]]
    settings = [[{k: s[k] for k in ("key", "label", "value")} for s in entry["optional_args"]] for entry in endpoints]
    assert [
        (entry["name"], entry["title"], entry["variant"], entry["text"], entry["settings"])
        for entry in NOTEBOOK["sections"]
    ] == [
        (entry["path"][1:], entry["title"], entry["variant"], entry["pre"], options)
        for entry, options in zip(endpoints, settings)
    ]


@pytest.mark.parametrize("graph", MODELS.values(), ids=MODELS)
@pytest.mark.parametrize("name", [entry["name"] for entry in SECTIONS])
def test_results_match(name, graph):
    if "numerical_simulations" in name and graph in NEVER_STABLE:
        pytest.skip("qmm 0.4.14 looks for a stable matrix forever, here and in the original")
    check(name, graph, **({"n_sim": "200"} if "simulation" in name else {}))


@pytest.mark.parametrize("name", [entry["name"] for entry in SECTIONS])
def test_results_match_for_a_larger_model(name):
    check(name, MESOCOSM, **({"n_sim": "20"} if "simulation" in name else {}))


@pytest.mark.parametrize("name", [entry["name"] for entry in SECTIONS if "simulation" in entry["name"]])
def test_default_simulations_match(name):
    assert check(name, SNOWSHOE) == (200, "text/html")


@pytest.mark.parametrize("source, target", [("V", "P"), ("P", "V"), ("H", "H"), ("V", ""), (None, "P"), ("V", "nope")])
@pytest.mark.parametrize(
    "name", ["paths", "path_metrics", "symbolic_paths", "symbolic_complementary_feedback", "symbolic_system_paths"]
)
def test_sources_and_targets_match(name, source, target):
    check(name, SNOWSHOE, source=source, target=target)


@pytest.mark.parametrize(
    "name, settings",
    [
        (name, {"perturb": node})
        for name in ("symbolic_adjoint_matrix", "symbolic_life_expectancy_birth", "symbolic_life_expectancy_death")
        for node in ("H", "", " ", "nope")
    ]
    + [
        (name, {"level": level})
        for name in (
            "symbolic_system_feedback",
            "net_structural_sensitivity",
            "absolute_structural_sensitivity",
            "weighted_structural_sensitivity",
        )
        for level in ("0", "2", "", "9", "x")
    ]
    + [
        (name, {"t1": t1, "t2": t2})
        for name in ("predictions_weighted_predictions", "predictions_sign_determinacy", "predictions_life_expectancy")
        for t1, t2 in (("0.3", "0.6"), ("0", "0"), ("x", "1"))
    ]
    + [
        (name, {"method": method})
        for name in ("sign_determinacy", "predictions_sign_determinacy")
        for method in ("95_bound", "nope")
    ]
    + [
        (name, {"n_sim": "300", "dist": dist})
        for name in ("numerical_simulations", "predictions_numerical_simulations")
        for dist in ("weak", "moderate", "strong", "nope")
    ]
    + [("simulation_stability", {"n_sim": n_sim}) for n_sim in ("50", "0", "many")],
)
def test_changed_settings_match(name, settings):
    check(name, SNOWSHOE, **settings)


def test_simulations_that_run_together_match():
    names = ["numerical_simulations", "predictions_numerical_simulations", "simulation_stability"]
    settings = {"n_sim": "500", "dist": "uniform", "t1": "0.8", "t2": "1"}

    def run(name):
        entry = next(entry for entry in SECTIONS if entry["name"] == name)
        return NOTEBOOK["respond"](name, SNOWSHOE, {s["key"]: settings[s["key"]] for s in entry["settings"]})

    alone = [run(name) for name in names]
    with ThreadPoolExecutor() as pool:
        together = list(pool.map(run, names * 3))
    assert together[:2] == together[3:5] == together[6:8] == alone[:2]


def test_random_state_outlives_the_session_that_made_it(monkeypatch):
    monkeypatch.delattr(sidebar, "np")  # marimo clears a notebook's names when its page closes
    with ThreadPoolExecutor() as pool:
        assert pool.submit(lambda: stability.np.abs(stability.np.random.seed(1) or -1)).result() == 1
