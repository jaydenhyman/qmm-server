# /// script
# requires-python = "==3.12.*"
# dependencies = [
#     "anywidget==0.11.0",
#     "marimo==0.26.1",
#     "networkx==3.7",
#     "numba==0.68.1",
#     "numpy==1.26.4",
#     "pandas==3.0.6",
#     "qmm-core==0.4.14",
#     "sympy==1.14.0",
#     "traitlets==5.16.1",
# ]
# ///
"""The classic Digraph Builder analysis sidebar as one marimo notebook."""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full", app_title="QMM analysis")

with app.setup(hide_code=True):
    import os
    import sys
    import threading
    import traceback
    from types import FunctionType

    import anywidget
    import marimo as mo
    import numpy as np
    import pandas as pd
    import qmm
    import sympy as sp
    import traitlets
    from qmm.core import helper, press
    from qmm.core import stability as stability_tests

    pd.set_option("display.max_colwidth", None)

    class OwnRandomState(threading.local):
        """NumPy with a random state for each thread, so simulations that run together stay reproducible.

        It outlives the browser session that made it, so it uses nothing from the notebook.
        """

        def __init__(self, numpy):
            self.numpy = numpy
            self.random = numpy.random.RandomState()

        def __getattr__(self, name):
            return getattr(self.numpy, name)

    if press.np is np:  # browser sessions share these modules
        _numpy = OwnRandomState(np)
        _sampler = FunctionType(helper._random_sampler.__code__, vars(helper) | {"np": _numpy})
        for _module in (press, stability_tests):
            _module.np, _module._random_sampler = _numpy, _sampler


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    # QMM analysis sidebar

    Each section of the sidebar is a `section(...)` in the cells below: its name, title, description,
    calculation and settings. Edit one and run the cell to change what the sidebar shows.
    """) if mo.app_meta().mode == "edit" else None
    return


@app.function(hide_code=True)
def section(name, title, text="", run=None, settings=(), variant="body1", index=True):
    """A section of the sidebar. Without a calculation it is a heading."""
    return {
        "name": name,
        "title": title,
        "text": text,
        "run": run,
        "settings": [dict(zip(("key", "label", "value"), setting)) for setting in settings],
        "variant": variant,
        "index": index,
    }


@app.function(hide_code=True)
def grid(G, values, kind=int):
    """A matrix with a labelled row and column for each variable."""
    nodes = qmm.get_nodes(G, "state")
    return pd.DataFrame(np.array(values).astype(kind), index=nodes, columns=nodes)


@app.function(hide_code=True)
def predictions(G, values, t1, t2):
    nodes = qmm.get_nodes(G, "state")
    values = np.array(values).astype(float)
    return qmm.table_of_predictions(values, t1=float(t1), t2=float(t2), index=nodes, columns=nodes)


@app.function(hide_code=True)
def rounded(frame):
    """Round the last column to two decimals."""
    frame.iloc[:, -1] = frame.iloc[:, -1].astype(float).round(2)
    return frame


@app.function(hide_code=True)
def optional(value):
    """A setting the modeller may leave blank."""
    return value if value and value.strip() else None


@app.function(hide_code=True)
def level_of(value):
    return int(value) if optional(value) else None


@app.function(hide_code=True)
def between(calculate):
    """Run a calculation from a source to a target node, or ask for them when both are blank."""
    return lambda G, source, target: (
        calculate(G, source=source, target=target) if source or target else "Enter source and target nodes"
    )


@app.cell(hide_code=True)
def _():
    structure = [
        section(
            "heading_model_structure",
            "Model structure",
            "Definition of system structure from a signed digraph model.",
            variant="h5",
        ),
        section(
            "interaction_matrix",
            "Interaction matrix",
            r"Qualitatively specified matrix $\mathbf{A}$ detailing the sign ($+a_{ij}$, $-a_{ij}$, 0) of direct effects in a system of interacting variables. Each $a_{ij}$ element represents the per-capita rate at which a system variable affects another and corresponds to a link or edge in a signed digraph. Interpreted as the direct effect of variable $j$ on variable $i$, where matrix rows (columns) represent graph links entering (leaving) a variable. The sign structure of this matrix, or its corresponding signed digraph, is taken to represent system or model structure; qualitatively specified, it is identical to the Community or Jacobian matrix.",
            lambda G: grid(G, qmm.create_matrix(G, form="signed")),
        ),
    ]
    return (structure,)


@app.cell(hide_code=True)
def _():
    stability = [
        section(
            "heading_qualitative_stability",
            "Qualitative stability",
            "Qualitative analysis of system stability and conditional stability metrics.",
            variant="h5",
        ),
        section(
            "sign_stability",
            "Sign-stability conditions and tests",
            "Analysis of the sign structure of a system to determine whether it is sign stable or not, such that a quantitatively specified matrix that conforms to the system's structure will be stable no matter the magnitude or strength of the $a_{ij}$ interactions. A system that is determined to not be sign stable is not necessarily unstable, rather it may have a set of conditions where stability is possible based on the relative strength or weakness of specific interactions. Based on its sign structure, a system can be sign stable, conditionally stable, or sign unstable (i.e., no scope for stability under any circumstance).",
            lambda G: pd.DataFrame(qmm.sign_stability(G)),
            index=False,
        ),
        section(
            "system_feedback",
            "Weighted feedback",
            "A ratio of the net to the total or absolute number of feedback cycles for a given level of the system (e.g., given three positively signed feedback cycles and one that is negatively signed, there would be a net number of two divided by a total of four, and a weighted feedback value of 0.5). Higher levels of weighted feedback generally correspond to an increased potential for system stability. Low values of weighted feedback generally indicate excessive positive feedback a that level of the system, which can contribute to instability through unchecked growth or decay for system variables.",
            lambda G: rounded(qmm.feedback_metrics(G)),
            index=False,
        ),
        section(
            "hurwitz_determinants",
            "Weighted determinants",
            "Similar to weighted feedback, a ratio of the net to the total number of terms in calculation of Hurwitz determinants. Weighted determinant values are judged in relation to a threshold value for a system of the same size (i.e., model c-type system) and provide a metric to assess the relative balance of higher versus lower level system feedback. Weighted determinants greater than the standard for model c-type system have a higher scope for stability than those that are less than the standard, with the latter being prone to instability through undamped oscillations.",
            lambda G: rounded(qmm.determinants_metrics(G)),
            index=False,
        ),
        section(
            "conditional_stability",
            "Stability metrics and model class",
            "Summary of stability metrics and model classification. Class I models are prone to instability due to excessive positive feedback and class II models are prone to instability due to excessive higher level feedback (or conversely, insufficient lower level feedback).",
            lambda G: qmm.conditional_stability(G),
            index=False,
        ),
        section(
            "simulation_stability",
            "Numerical simulation of matrix stability",
            "Summary of numerical simulations of matrices with interaction strengths randomly specified, with proportion of matrices that pass or fail Hurwitz criteria.",
            lambda G, n_sim: qmm.simulation_stability(G, int(n_sim)),
            [("n_sim", "Number of Simulations", 10000)],
            index=False,
        ),
    ]
    return (stability,)


@app.cell(hide_code=True)
def _():
    def _simulate(G, n_sim, dist, **options):
        return qmm.numerical_simulations(G, n_sim=int(n_sim), dist=dist, **options)

    abundance = [
        section(
            "heading_press_perturbation",
            "Press perturbation",
            "Qualitative analysis to predict changes in a system's equilibrium due to the sustained change of a parameter affecting a variable's rate of growth.",
            variant="h5",
        ),
        section(
            "heading_change_in_abundance",
            "Change in abundance",
            "Qualitative analysis to predict changes in the equilibrium abundance of system variables due to the sustained change in a parameter that affects a variable's rate of growth.",
            variant="h6",
        ),
        section(
            "adjoint",
            "Adjoint matrix",
            "Qualitative predictions of change in abundance due to positive input to a variable. An input to the system is read down columns and responses predictions across rows. By convention, results are presented for a positive input; for negative inputs the signs of the responses are switched (i.e., multiplied by -1). The numbers in the adjoint matrix elements are a count of the net number of direct and indirect effects in a response prediction. A zero is due to an equal number of positive and negative effects, or a complete absence of effects, in a response prediction.",
            lambda G: grid(G, qmm.adjoint_matrix(G, "signed")),
        ),
        section(
            "absolute_feedback",
            "Absolute feedback matrix",
            "The total number of direct and indirect effects, either positive or negative in sign, in a response prediction of the adjoint matrix.",
            lambda G: grid(G, qmm.absolute_feedback_matrix(G)),
        ),
        section(
            "weighted_predictions",
            "Weighted-predictions matrix",
            "Ratio of the net to absolute number of effects in adjoint matrix predictions.",
            lambda G: grid(G, qmm.weighted_predictions_matrix(G, as_nan=False, as_abs=True), float).round(2),
        ),
        section(
            "sign_determinacy",
            "Probability sign determinacy",
            "Probability of sign determinacy of adjoint matrix predictions. Based on a standard set of numerical simulation results conditioned on the weighted prediction and absolute feedback matrices.",
            lambda G, method: grid(
                G, qmm.sign_determinacy_matrix(G, method=method, as_nan=True, as_abs=True), float
            ).round(2),
            [("method", "Method", "average")],
        ),
        section(
            "numerical_simulations",
            "Numerical simulation results",
            "Proportion of predictions in numerical simulation matrices with same sign as adjoint matrix predictions.",
            lambda G, n_sim, dist: grid(
                G, _simulate(G, n_sim, dist, as_nan=True, as_abs=False, positive_only=False, match_adjoint=True), float
            ).round(2),
            [("n_sim", "Number of Simulations", 10000), ("dist", "Distribution", "uniform")],
        ),
        section("heading_prediction_tables", "Prediction tables", variant="h6"),
        section(
            "predictions_weighted_predictions",
            "Weighted-predictions",
            "Qualitative response predictions for change in abundance based on weighted prediction values chosen for ambiguous, likely and sign determined responses.",
            lambda G, t1, t2: predictions(G, qmm.weighted_predictions_matrix(G), t1, t2),
            [("t1", "Threshold 1", 0.5), ("t2", "Threshold 2", 1)],
        ),
        section(
            "predictions_sign_determinacy",
            "Sign determinacy",
            "Qualitative response predictions for change in abundance based on level of probability chosen for ambiguous, likely and sign determined responses.",
            lambda G, t1, t2, method: predictions(G, qmm.sign_determinacy_matrix(G, method=method), t1, t2),
            [("t1", "Threshold 1", 0.8), ("t2", "Threshold 2", 1), ("method", "Method", "average")],
        ),
        section(
            "predictions_numerical_simulations",
            "Numerical simulations",
            "Qualitative response predictions for change in abundance based on proportion of numerical simulations chosen for ambiguous, likely and sign determined responses.",
            lambda G, t1, t2, n_sim, dist: predictions(G, _simulate(G, n_sim, dist), t1, t2),
            [
                ("t1", "Threshold 1", 0.8),
                ("t2", "Threshold 2", 1),
                ("n_sim", "Number of Simulations", 10000),
                ("dist", "Distribution", "uniform"),
            ],
        ),
    ]
    return (abundance,)


@app.cell(hide_code=True)
def _():
    def _table(G, t1, t2):
        birth, death = (
            predictions(G, qmm.weighted_predictions_life_expectancy(G, type=kind), t1, t2)
            for kind in ("birth", "death")
        )
        nodes = qmm.get_nodes(G, "state")
        return qmm.compare_predictions(birth, death).set_axis(nodes).set_axis(nodes, axis=1)

    def _weighted(G, kind):
        values = qmm.weighted_predictions_life_expectancy(G, type=kind, as_nan=False, as_abs=True)
        return grid(G, values, float).round(2)

    life_expectancy = [
        section(
            "heading_change_in_life_expectancy",
            r"Change in life expectancy $\Delta\mathbf{E}$",
            "Qualitative analysis to predict changes in life expectancy of system variables due to the sustained change in a parameter that affects a variable's rate of growth.",
            variant="h6",
        ),
        section(
            "birth_matrix",
            "Birth matrix",
            r"Matrix of positive elements of interaction matrix $\mathbf{A}$ detailing rates of birth or immigration.",
            lambda G: grid(G, qmm.birth_matrix(G, form="signed")),
        ),
        section(
            "death_matrix",
            "Death matrix",
            r"Matrix of negative elements of interaction matrix $\mathbf{A}$ detailing rates of death or emigration.",
            lambda G: grid(G, qmm.death_matrix(G, form="signed")),
        ),
        section(
            "net_life_expectancy_change_birth",
            r"$\Delta\mathbf{E}^B$: birth input",
            r"Qualitative predictions of change in life expectancy due to positive input resulting from a sustained change in a rate of birth or immigration. An input to the system is read down columns and responses predictions across rows. By convention, results are presented for a positive input (i.e., increase rate of birth); for negative inputs the signs of the responses are switched (i.e., multiplied by -1). The numbers in the $\Delta\mathbf{E}^B$ matrix elements are a count of the net number of direct and indirect effects in a response prediction. A zero is due to an equal number of positive and negative effects, or a complete absence of effects, in a response prediction.",
            lambda G: grid(G, qmm.net_life_expectancy_change(G, type="birth")),
        ),
        section(
            "net_life_expectancy_change_death",
            r"$\Delta\mathbf{E}^D$: death input",
            r"Qualitative predictions of change in life expectancy due to positive input resulting from a sustained change in a rate of death or emigration. An input to the system is read down columns and responses predictions across rows. By convention, results are presented for a positive input (i.e., decreased rate of death); for negative inputs the signs of the responses are switched (i.e., multiplied by -1). The numbers in the $\Delta\mathbf{E}^D$ matrix elements are a count of the net number of direct and indirect effects in a response prediction. A zero is due to an equal number of positive and negative effects, or a complete absence of effects, in a response prediction.",
            lambda G: grid(G, qmm.net_life_expectancy_change(G, type="death")),
        ),
        section(
            "absolute_life_expectancy_change_birth",
            r"Absolute $\Delta\mathbf{E}^B$: birth input",
            r"The total or absolute number of direct and indirect effects, either positive or negative in sign, in a response prediction of the $\Delta\mathbf{E}^B$ matrix.",
            lambda G: grid(G, qmm.absolute_life_expectancy_change(G, type="birth")),
        ),
        section(
            "absolute_life_expectancy_change_death",
            r"Absolute $\Delta\mathbf{E}^D$: death input",
            r"The total or absolute number of direct and indirect effects, either positive or negative in sign, in a response prediction of the $\Delta\mathbf{E}^D$ matrix.",
            lambda G: grid(G, qmm.absolute_life_expectancy_change(G, type="death")),
        ),
        section(
            "weighted_predictions_life_expectancy_birth",
            r"$\Delta\mathbf{E}^B$ weighted-predictions: birth input",
            r"Ratio of the net to absolute number of effects in $\Delta\mathbf{E}^B$ matrix predictions.",
            lambda G: _weighted(G, "birth"),
        ),
        section(
            "weighted_predictions_life_expectancy_death",
            r"$\Delta\mathbf{E}^D$ weighted-predictions: death input",
            r"Ratio of the net to absolute number of effects in $\Delta\mathbf{E}^D$ matrix predictions",
            lambda G: _weighted(G, "death"),
        ),
        section(
            "predictions_life_expectancy",
            r"$\Delta\mathbf{E}^{B,D}$ prediction table",
            r"Qualitative predictions for change in life expectancy due to a positive input to a system variable. Positive inputs to due to change in rates of birth or immigration (B), or rates of death or emigration (D) are distinguished along trace (i.e., $\Delta\mathbf{E}_{ij}^{B,D}$), with off-diagonal elements the same for either source of input.",
            _table,
            [("t1", "Threshold 1", 0.5), ("t2", "Threshold 2", 1)],
        ),
    ]
    return (life_expectancy,)


@app.cell(hide_code=True)
def _():
    def _cycles(G):
        try:
            return qmm.cycles_table(G)
        except ValueError as error:
            return {"error": str(error)}

    def _paths(G, source, target):
        try:
            found = qmm.paths_table(G, source=source, target=target)
        except ValueError as error:
            return {"error": str(error)}
        return {"error": "No paths found between the specified source and target."} if found is None else found

    _nodes = [("source", "Source Node", None), ("target", "Target Node", None)]
    feedback_paths = [
        section(
            "heading_system_feedback_paths",
            "System feedback and selected paths",
            "Detail of all conjunct feedback cycles of length 1 to $n$, and paths leading from selected input variable to selected response variable.",
            variant="h6",
        ),
        section(
            "cycles",
            "Conjunct feedback cycles",
            "Feedback cycles composed of cyclical conjunct links of length 1 to $n$.",
            _cycles,
        ),
        section(
            "paths",
            "Paths",
            "Sequence of interactions or links leading from input variable $j$ to response variable $i$.",
            between(_paths),
            _nodes,
        ),
        section(
            "path_metrics",
            "Paths and complements summary",
            "Summary of paths and complements for selected input and response variables.",
            between(lambda G, **nodes: pd.DataFrame(qmm.path_metrics(G, **nodes))),
            _nodes,
        ),
    ]
    return (feedback_paths,)


@app.cell(hide_code=True)
def _():
    def _determinants(G):
        if len(qmm.get_nodes(G, "state")) >= 5:
            return "System too large to analyse symbolic Hurwitz determinants."
        return qmm.hurwitz_determinants(G, form="symbolic", level=None)

    _perturb = [("perturb", "Perturbed Node", None)]
    _level = [("level", "Level", None)]
    _nodes = [("source", "Source Node", None), ("target", "Target Node", None)]
    symbolic = [
        section(
            "heading_symbolic_analyses",
            "Symbolic analyses",
            "Qualitative analyses with symbolic algebra.",
            variant="h5",
        ),
        section("heading_symbolic_model_structure", "Model structure", variant="h6"),
        section(
            "symbolic_interaction_matrix",
            "Interaction matrix",
            r"Qualitatively specified matrix $\mathbf{A}$ detailing the sign ($+a_{ij}$, $-a_{ij}$, 0) of direct effects in a system of interacting variables. Each $a_{ij}$ element represents the per-capita rate at which a system variable affects another and corresponds to a link or edge in a signed digraph. Interpreted as the direct effect of variable $j$ on variable $i$, where matrix rows (columns) represent graph links entering (leaving) a variable. The sign structure of this matrix, or its corresponding signed digraph, is taken to represent system or model structure; qualitatively specified, it is identical to the Community or Jacobian matrix.",
            lambda G: qmm.create_matrix(G, form="symbolic"),
        ),
        section(
            "symbolic_adjoint_matrix",
            "Predicted change in abundance",
            "Adjoint matrix response predictions with direct and indirect effects details in symbolic algebra.",
            lambda G, perturb: qmm.adjoint_matrix(G, form="symbolic", perturb=optional(perturb)),
            _perturb,
        ),
        section(
            "symbolic_life_expectancy_birth",
            r"$\Delta\mathbf{E}^B$: birth input",
            "Life expectancy (birth input) response predictions with direct and indirect effects details in symbolic algebra.",
            lambda G, perturb: qmm.life_expectancy_change(G, type="birth", perturb=optional(perturb)),
            _perturb,
        ),
        section(
            "symbolic_life_expectancy_death",
            r"$\Delta\mathbf{E}^D$: death input",
            "Life expectancy (death input) response predictions with direct and indirect effects details in symbolic algebra.",
            lambda G, perturb: qmm.life_expectancy_change(G, type="death", perturb=optional(perturb)),
            _perturb,
        ),
        section("heading_symbolic_qualitative_stability", "Qualitative stability", variant="h6"),
        section(
            "symbolic_system_feedback",
            "System feedback",
            "Listing of feedback cycles of length 1 to $n$, composed of conjunct cycles and products of conjunct and disjunct cycles.",
            lambda G, level: qmm.system_feedback(G, form="symbolic", level=level_of(level)),
            _level,
        ),
        section(
            "symbolic_hurwitz_determinants",
            "Hurwitz determinants",
            "Listing of 1 to $n$ Hurwitz determinants.",
            _determinants,
        ),
        section("heading_symbolic_selected_input_response", "Selected input-response", variant="h6"),
        section(
            "symbolic_paths",
            "Paths",
            "Sequence of interactions or links leading from input variable $j$ to response variable $i$.",
            between(lambda G, **nodes: qmm.get_paths(G, form="symbolic", **nodes)),
            _nodes,
        ),
        section(
            "symbolic_complementary_feedback",
            "Complements",
            "Listing of complementary subsystems, which are composed of variables not on the path from input variable $j$ to response variable $i$.",
            between(lambda G, **nodes: qmm.complementary_feedback(G, form="symbolic", **nodes)),
            _nodes,
        ),
        section(
            "symbolic_system_paths",
            "Path-complement products",
            "Path-complement products associated with the response of variable $i$ due to input to variable $j$.",
            between(lambda G, **nodes: qmm.system_paths(G, form="symbolic", **nodes)),
            _nodes,
        ),
    ]
    return (symbolic,)


@app.cell(hide_code=True)
def _():
    _level = [("level", "Level", None)]
    extensions = [
        section("heading_extensions", "Extensions and experemental analyses", variant="h5"),
        section("heading_structural_sensitivity", "Structural sensitivity", variant="h6"),
        section(
            "net_structural_sensitivity",
            "Net",
            "",
            lambda G, level: grid(G, qmm.net_structural_sensitivity(G, level=level_of(level))),
            _level,
        ),
        section(
            "absolute_structural_sensitivity",
            "Absolute",
            "",
            lambda G, level: grid(G, qmm.absolute_structural_sensitivity(G, level=level_of(level))),
            _level,
        ),
        section(
            "weighted_structural_sensitivity",
            "Weighted",
            "",
            lambda G, level: grid(G, qmm.weighted_structural_sensitivity(G, level=level_of(level)).evalf(2), float),
            _level,
        ),
        section(
            "symbolic_structural_sensitivity",
            "Stability/symbolic",
            "",
            lambda G: qmm.structural_sensitivity(G, level=None),
        ),
    ]
    return (extensions,)


@app.cell(hide_code=True)
def _(abundance, extensions, feedback_paths, life_expectancy, stability, structure, symbolic):
    sections = structure + stability + abundance + life_expectancy + feedback_paths + symbolic + extensions
    _by_name = {entry["name"]: entry for entry in sections}

    def respond(name, graph, settings):
        """Run a section on a model. Returns a content type and the result, as the original server did.

        The sidebar shows nothing for results with a charset in their type, so an error is blank there.
        """
        entry = _by_name[name]
        try:
            G = qmm.import_digraph(graph, file_path=False)
            try:
                G = qmm.define_input_output(G)
            except ValueError as error:
                return "application/json", {"warning": f"Invalid model: {error}"}
            if qmm.get_nodes(G, "input") or qmm.get_nodes(G, "output"):
                return "application/json", {"error": "Invalid model."}
            result = entry["run"](G, **settings)
            if isinstance(result, dict):
                return "application/json", result
            if isinstance(result, str):
                return "text/html; charset=utf-8", result
            if isinstance(result, pd.DataFrame):
                style = "table is-striped is-hoverable is-bordered is-fullwidth"
                return "text/html", result.to_html(
                    index=entry["index"], classes=style, justify="left", border=0, na_rep=""
                )
            return "text/plain", f"${sp.latex(result)}$"
        except Exception:  # noqa: BLE001 - any failure is a server error in the original
            traceback.print_exc(file=sys.__stderr__)
            return "text/html; charset=utf-8", "Internal Server Error"

    return respond, sections


@app.cell(hide_code=True)
def _():
    _libraries = "https://cdn.jsdelivr.net/npm"
    # The page inside the sidebar. It loads the versions of React, MUI, MathJax and Bulma the original used.
    page = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>QMM analysis</title>
<script>
  window.MathJax = {
    loader: {load: ['input/tex', 'output/chtml']},
    tex: {inlineMath: [['$', '$']], displayMath: [['$$', '$$']], processEscapes: true},
    startup: {typeset: false},
  };
</script>
<script crossorigin="anonymous" integrity="sha384-DGyLxAyjq0f9SPpVevD6IgztCFlnMF6oW/XQGmfe+IsZ8TqEiDrcHkMLKI6fiB/Z" src="https://cdn.jsdelivr.net/npm/react@18.3.1/umd/react.production.min.js"></script>
<script crossorigin="anonymous" integrity="sha384-gTGxhz21lVGYNMcdJOyq01Edg0jhn/c22nsx0kyqP0TxaV5WVdsSH1fSDUf5YJj1" src="https://cdn.jsdelivr.net/npm/react-dom@18.3.1/umd/react-dom.production.min.js"></script>
<script crossorigin="anonymous" integrity="sha384-oPqK/uK2yM+33o3n338j/A1drYoXgW+WZ6dI4ZRU2tRyR0SuW7P8Ey2h6vp8B7R6" src="https://cdn.jsdelivr.net/npm/@mui/material@5.16.0/umd/material-ui.production.min.js"></script>
<script crossorigin="anonymous" integrity="sha384-Wuix6BuhrWbjDBs24bXrjf4ZQ5aFeFWBuKkFekO2t8xFU0iNaLQfp2K6/1Nxveei" src="https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-mml-chtml.js"></script>
</head>
<body>
<div id="root">The sidebar needs an internet connection to load its page.</div>
<link crossorigin="anonymous" integrity="sha384-HmYpsz2Aa9Gh3JlkCoh8kUJ2mUKJKTnkyC2Lzt8aLzpPOpnDe8KpFE2xNiBpMDou" href="https://cdn.jsdelivr.net/npm/bulma@0.9.4/css/bulma.min.css" rel="stylesheet">
<style>
  html, body { height: 100%; margin: 0; padding: 0; }
  .table-container { padding: 1rem; }
  table { font-size: 0.8rem; }
</style>
<script>
const { createElement: h, useEffect, useLayoutEffect, useRef, useState } = React;
const {
  Accordion, AccordionActions, AccordionDetails, AccordionSummary, Alert, Box, Button, CircularProgress,
  Dialog, DialogActions, DialogContent, DialogTitle, IconButton, Snackbar, Stack, SvgIcon, TextField, Typography,
} = MaterialUI;

const icon = (path, props) => h(SvgIcon, props, h('path', { d: path }));
const EXPAND = 'M16.59 8.59 12 13.17 7.41 8.59 6 10l6 6 6-6z';
const REFRESH = 'M17.65 6.35C16.2 4.9 14.21 4 12 4c-4.42 0-7.99 3.58-7.99 8s3.57 8 7.99 8c3.73 0 6.84-2.55 7.73-6h-2.08c-.82 2.33-3.04 4-5.65 4-3.31 0-6-2.69-6-6s2.69-6 6-6c1.66 0 3.14.69 4.22 1.78L13 11h7V4z';
const FULL_SCREEN = 'M7 14H5v5h5v-2H7zm-2-4h2V7h3V5H5zm12 7h-3v2h5v-5h-2zM14 5v2h3v3h2V5z';
const COPY = 'M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z';
const CLOSE = 'M19 6.41 17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z';

/** Text or HTML with its $formulas$ drawn by MathJax. */
function Formulas({ text, html, inline }) {
  const ref = useRef();
  useLayoutEffect(() => {
    const element = ref.current;
    if (html) element.innerHTML = html;
    else element.textContent = text;
    MathJax.startup.promise = MathJax.startup.promise.then(() => {
      MathJax.typesetClear([element]);
      return MathJax.typesetPromise([element]);
    }).catch(console.error);
  }, [text, html]);
  return h('span', { ref, style: { display: inline ? 'inline' : 'block' } });
}

/** A table as the page shows it, with tabs between the cells. Arrows are the only formulas in tables. */
const tabbed = (html) => {
  const { rows } = new DOMParser().parseFromString(html, 'text/html').querySelector('table');
  const words = (cell) => cell.textContent.replace(/\s+/g, ' ')
    .replaceAll('$\\rightarrow$', '→').replaceAll('$\\multimap$', '⊸');
  return Array.from(rows, (row) => Array.from(row.cells, words).join('\t')).join('\n');
};

const copyText = async (text) => {
  try {
    await navigator.clipboard.writeText(text);
  } catch { // browsers have no clipboard for a page from another computer without https, but still copy this way
    let copied = false;
    const put = (event) => {
      event.clipboardData.setData('text/plain', text);
      event.preventDefault();
      copied = true;
    };
    document.addEventListener('copy', put);
    document.execCommand('copy');
    document.removeEventListener('copy', put);
    if (!copied) throw Error('The browser did not copy');
  }
};

/** Sits in the empty strip above a table, so the table stays where it was. */
function CopyTable({ html }) {
  const [note, setNote] = useState('');
  useEffect(() => {
    const timer = setTimeout(() => setNote(''), 1500);
    return () => clearTimeout(timer);
  }, [note]);
  const copy = () => copyText(tabbed(html)).then(() => setNote('Copied'), () => setNote('Could not copy'));
  return h(Stack, {
    direction: 'row', alignItems: 'center', sx: { position: 'absolute', top: 0, right: '1rem', height: '1rem' },
  },
  h(Typography, { role: 'status', variant: 'caption', color: 'text.secondary' }, note),
  h(IconButton, { onClick: copy, title: 'Copy table', sx: { p: '5px', mr: '-5px' } }, icon(COPY, { sx: { fontSize: 14 } })));
}

function Result({ response }) {
  if (response?.type === 'text/plain') return h('div', null, h('pre', null, h(Formulas, { text: response.data })));
  if (response?.type === 'application/json') return h('pre', null, JSON.stringify(response, null, 2));
  if (response?.type === 'text/html') {
    return h(Box, { sx: { position: 'relative' } },
      h(Formulas, { html: `<div class="table-container">${response.data}</div>` }),
      h(CopyTable, { html: response.data }));
  }
  return null;
}

function Settings({ section, values, onChange, onRefresh }) {
  return h(React.Fragment, null,
    section.settings.map(({ key, label }) => h(TextField, {
      key, label, placeholder: label, name: key, size: 'small', margin: 'dense', sx: { mr: 1, mb: 1 },
      value: values[key] ?? '', onChange: (event) => onChange(section.name, key, event.target.value),
    })),
    h(IconButton, { onClick: () => onRefresh(section.name), size: 'small', 'aria-label': 'Refresh' }, icon(REFRESH)));
}

/** Opens a saved model when the page is not in Digraph Builder. */
function OpenModel({ onOpen, onProblem }) {
  const [title, setTitle] = useState('');
  const open = async (event) => {
    const [file] = event.target.files;
    event.target.value = '';
    if (!file) return;
    try {
      const model = JSON.parse(await file.text());
      if (!Array.isArray(model.nodes) || !Array.isArray(model.edges)) throw Error('it has no nodes and links');
      onOpen(model);
      setTitle(model.meta?.title || file.name);
    } catch (error) {
      onProblem(`${file.name} is not a Digraph Builder model: ${error.message}`);
    }
  };
  return h(Stack, { direction: 'row', alignItems: 'center', spacing: 2, sx: { my: 1 } },
    h(Button, { component: 'label', variant: 'outlined', sx: { flexShrink: 0 } }, 'Open model',
      h('input', { type: 'file', accept: '.json', onChange: open, hidden: true })),
    h(Typography, null, title || 'Save a model in Digraph Builder, then open it here.'));
}

function Sidebar({ sections, analyse, onOpen }) {
  const [settings, setSettings] = useState(() => Object.fromEntries(sections.map((section) => (
    [section.name, Object.fromEntries(section.settings.map(({ key, value }) => [key, value]))]))));
  const [expanded, setExpanded] = useState({});
  const [responses, setResponses] = useState({});
  const [loading, setLoading] = useState({});
  const [fullScreen, setFullScreen] = useState(null);
  const [problem, setProblem] = useState({ open: false });
  const showProblem = (message) => setProblem({ open: true, message });

  const refresh = async (name) => {
    if (name.startsWith('heading_')) return;
    setLoading((all) => ({ ...all, [name]: true }));
    try {
      const response = await analyse(name, settings[name]);
      setResponses((all) => ({ ...all, [name]: response }));
    } catch (error) {
      showProblem(`Error fetching result for /${name}: ${error.message}`);
    }
    setLoading((all) => ({ ...all, [name]: false }));
  };
  const change = (name, key, value) => setSettings((all) => ({ ...all, [name]: { ...all[name], [key]: value } }));
  const controls = (section) => h(Settings, {
    section, values: settings[section.name], onChange: change, onRefresh: refresh,
  });

  // Digraph Builder can let the page fill the screen. Otherwise the dialog fills the sidebar.
  const openFullScreen = (section) => {
    setFullScreen(section);
    if (!onOpen && document.fullscreenEnabled) document.documentElement.requestFullscreen().catch(() => {});
  };
  const closeFullScreen = () => {
    setFullScreen(null);
    if (document.fullscreenElement) document.exitFullscreen();
  };
  useEffect(() => {
    document.onfullscreenchange = () => { if (!document.fullscreenElement) setFullScreen(null); };
  }, []);

  const closeProblem = () => setProblem((last) => ({ ...last, open: false }));
  return h(Stack, { sx: { p: 2 } },
    onOpen && h(OpenModel, { onOpen, onProblem: showProblem }),
    h(Box, { sx: { my: 2 } },
      sections.map((section) => h(Accordion, {
        key: section.name,
        expanded: Boolean(expanded[section.name]),
        onChange: (event, open) => {
          setExpanded((all) => ({ ...all, [section.name]: open }));
          if (open) refresh(section.name);
        },
        elevation: 0,
        square: true,
      },
      h(AccordionSummary, {
        expandIcon: icon(EXPAND), 'aria-controls': `/${section.name}-content`, id: `/${section.name}-header`,
      }, h(Typography, { variant: section.variant }, h(Formulas, { text: section.title, inline: true }))),
      h(AccordionDetails, { sx: { mt: -3 } },
        section.text && h(Formulas, { text: section.text }),
        loading[section.name] ? h(CircularProgress) : h(Result, { response: responses[section.name] })),
      h(AccordionActions, { sx: { justifyContent: 'flex-start' } },
        controls(section),
        h(Stack, { direction: 'row', justifyContent: 'flex-end', sx: { width: '100%' } },
          h(IconButton, { onClick: () => openFullScreen(section), size: 'small', 'aria-label': 'Open in Full Screen' },
            icon(FULL_SCREEN)))))),
      h(Button, { onClick: () => setExpanded({}), sx: { my: 2, mx: 1 } }, 'Collapse All'),
      h(Button, {
        onClick: () => sections.forEach(({ name }) => expanded[name] && refresh(name)), sx: { my: 2, mx: 1 },
      }, 'Refresh All')),
    fullScreen && h(Dialog, {
      open: true, onClose: closeFullScreen, fullWidth: true, maxWidth: 'xl',
      sx: { display: 'flex', alignItems: 'center', justifyContent: 'center' },
    },
    h(Box, { sx: { bgcolor: 'background.paper', p: 4, overflow: 'auto', position: 'relative' } },
      h(DialogTitle, null, fullScreen.name.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())),
      responses[fullScreen.name] && h(DialogContent, null,
        loading[fullScreen.name] ? h(CircularProgress) : h(Result, { response: responses[fullScreen.name] })),
      h(DialogActions, { sx: { display: 'flex', justifyContent: 'space-between' } },
        h(Stack, { direction: 'row', sx: { width: '100%' } }, controls(fullScreen)),
        h(Button, { onClick: closeFullScreen }, 'Close')))),
    h(Snackbar, {
      open: problem.open, autoHideDuration: 6000, onClose: closeProblem,
      anchorOrigin: { vertical: 'bottom', horizontal: 'center' },
    },
    h(Alert, {
      severity: 'error', variant: 'filled',
      action: h(IconButton, { size: 'small', 'aria-label': 'close', color: 'inherit', onClick: closeProblem },
        icon(CLOSE, { fontSize: 'small' })),
    }, problem.message)));
}

window.start = (options) => ReactDOM.createRoot(document.getElementById('root')).render(h(Sidebar, options));
</script>
</body>
</html>
""".replace(_libraries, os.environ.get("QMM_LIBRARIES", _libraries))  # qmm-server has its own copies
    return (page,)


@app.cell(hide_code=True)
def _():
    # Shows the page and connects it to Digraph Builder, which sends the model on request, and to Python.
    bridge = r"""
function render({ model, el }) {
  const waiting = new Map();
  const framed = window.parent !== window;
  let opened = { nodes: [], edges: [] };
  let count = 0;

  const receive = ({ id, ...response }) => {
    waiting.get(id)?.(response);
    waiting.delete(id);
  };
  model.on('msg:custom', receive);

  /** The model on the canvas now, or the one opened from a file. */
  const currentModel = () => (framed ? new Promise((resolve, reject) => {
    const listen = (event) => {
      if (event.source !== window.parent || event.data?.type !== 'digraph-builder:model') return;
      finish();
      resolve(event.data.model);
    };
    const timer = setTimeout(() => {
      finish();
      reject(Error('Digraph Builder did not send the model'));
    }, 5000);
    const finish = () => {
      clearTimeout(timer);
      window.removeEventListener('message', listen);
    };
    window.addEventListener('message', listen);
    window.parent.postMessage({ type: 'digraph-builder:get-model' }, '*');
  }) : opened);

  const analyse = async (name, settings) => {
    const { nodes, edges } = await currentModel();
    count += 1;
    const id = count;
    const response = new Promise((resolve) => { waiting.set(id, resolve); });
    await model.send({ id, name, settings, graph: { nodes, edges } });
    return response;
  };

  const frame = document.createElement('iframe');
  frame.title = 'QMM analysis';
  frame.style.cssText = model.get('fill')
    ? 'position:fixed;inset:0;width:100%;height:100%;max-width:none;max-height:none;margin:0;padding:0;border:0;background:#fff'
    : 'display:block;width:100%;height:80vh;border:0;background:#fff';
  frame.allow = 'clipboard-write; fullscreen';
  frame.srcdoc = model.get('page');
  frame.onload = () => frame.contentWindow.start?.({
    sections: model.get('sections'), analyse, onOpen: framed ? undefined : (next) => { opened = next; },
  });
  el.append(frame);
  if (model.get('fill') && frame.showPopover) { // above marimo's own menu
    frame.popover = 'manual';
    frame.showPopover();
    // Firefox puts it below marimo's page when full screen ends. Chrome does not, and crashes if it is shown again here.
    document.onfullscreenchange = () => {
      const top = frame.getRootNode().elementFromPoint(innerWidth / 2, innerHeight / 2);
      if (document.fullscreenElement || top === frame) return;
      frame.hidePopover();
      frame.showPopover();
    };
  }
  // Live updates stay off, as in the original. Subscribing only stops Digraph Builder's own "Model changed" notice.
  if (framed) window.parent.postMessage({ type: 'digraph-builder:subscribe', autoRefresh: true }, '*');
  return () => model.off('msg:custom', receive);
}
export default { render };
"""
    return (bridge,)


@app.cell(hide_code=True)
def _(bridge, page, respond, sections):
    class Sidebar(anywidget.AnyWidget):
        _esm = bridge
        page = traitlets.Unicode().tag(sync=True)
        sections = traitlets.List().tag(sync=True)
        fill = traitlets.Bool().tag(sync=True)

        def __init__(self, **values):
            super().__init__(**values)
            self.on_msg(
                lambda _, request, buffers: threading.Thread(target=self.answer, args=(request,), daemon=True).start()
            )

        def answer(self, request):
            kind, data = respond(request["name"], request["graph"], request["settings"])
            self.send({"id": request["id"], "type": kind, "data": data})

    Sidebar(
        page=page,
        sections=[{key: value for key, value in entry.items() if key not in ("run", "index")} for entry in sections],
        fill=mo.app_meta().mode == "run",
    )
    return


if __name__ == "__main__":
    app.run()
