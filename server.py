"""QMM REST API server.

This module provides a Flask-based REST API for the qmm-core package.
It dynamically creates endpoints for all qmm analysis functions.

Usage:
    python -m qmm.server
    # or
    qmm-server
"""

import inspect
import os
from typing import Union, Literal, get_args, get_origin

try:
    from flask import Flask, jsonify, make_response, request, Response
except ImportError:
    raise ImportError(
        "Flask is required for the server. Install with: pip install qmm-core[server]"
    )

import qmm
import qmm.core as qmm_core

try:
    from flask_cors import CORS
except ImportError:
    CORS = None


CORE_FUNCTIONS = [
    "import_digraph",
    "nodes_table",
    "edges_table",
    "create_matrix",
    "create_equations",
    "sign_stability",
    "system_feedback",
    "net_feedback",
    "absolute_feedback",
    "weighted_feedback",
    "feedback_metrics",
    "hurwitz_determinants",
    "net_determinants",
    "absolute_determinants",
    "weighted_determinants",
    "determinants_metrics",
    "conditional_stability",
    "simulation_stability",
    "adjoint_matrix",
    "absolute_feedback_matrix",
    "weighted_predictions_matrix",
    "sign_determinacy_matrix",
    "numerical_simulations",
    "qualitative_predictions",
    "matrix_to_predictions",
    "compare_predictions",
    "list_to_digraph",
    "digraph_to_list",
    "get_nodes",
    "get_positive",
    "get_negative",
    "get_weight",
    "sign_determinacy",
    "structural_sensitivity",
    "net_structural_sensitivity",
    "absolute_structural_sensitivity",
    "weighted_structural_sensitivity",
    "birth_matrix",
    "death_matrix",
    "life_expectancy_change",
    "net_life_expectancy_change",
    "absolute_life_expectancy_change",
    "weighted_predictions_life_expectancy",
    "get_paths",
    "paths_table",
    "get_cycles",
    "cycles_table",
    "complementary_feedback",
    "system_paths",
    "weighted_paths",
    "path_metrics",
    "define_input_output",
    "direct_effects",
    "cumulative_effects",
    "net_effects",
    "absolute_effects",
    "weighted_effects",
    "sign_determinacy_effects",
    "get_simulations",
    "simulation_effects",
    "simulations_table",
    "table_of_direct_effects",
    "table_of_effects",
    "table_of_predictions",
    "mutual_information",
    "marginal_likelihood",
    "model_validation",
    "posterior_predictions",
    "diagnose_observations",
    "bayes_factors",
]

EXCLUDED_FUNCTIONS = {
    "import_digraph",
    "matrix_to_predictions",
    "compare_predictions",
    "list_to_digraph",
    "digraph_to_list",
    "get_nodes",
    "get_positive",
    "get_negative",
    "get_weight",
    "sign_determinacy",
    "define_input_output",
    "get_simulations",
    "simulations_table",
    "mutual_information",
    "marginal_likelihood",
    "model_validation",
    "posterior_predictions",
    "diagnose_observations",
    "bayes_factors",
}

INCLUDED_FUNCTIONS = [name for name in CORE_FUNCTIONS if name not in EXCLUDED_FUNCTIONS]

DOCS_BASE_URL = "https://jaydenhyman.github.io/qmm/reference/#"
GRAPH_CHOICE_KEYS = {
    "perturb": "state_nodes",
    "source": "all_nodes",
    "target": "all_nodes",
}
OPTIONAL_REQUIRED_KEYS = {"source", "target"}
LEVEL_RANGE_OVERRIDES = {
    "structural_sensitivity": 1,
    "net_structural_sensitivity": 1,
    "absolute_structural_sensitivity": 1,
    "weighted_structural_sensitivity": 1,
}

ENDPOINT_DEFAULTS = {
    "qualitative_predictions": {"generator": qmm.numerical_simulations},
    "table_of_predictions": {"generator": qmm.numerical_simulations},
}


def build_graph(payload):
    graph_data = payload.get("graph")
    if not graph_data:
        return None, (jsonify({"error": "Graph data not provided"}), 400)

    G = qmm_core.import_digraph(graph_data, file_path=False)
    define_io = getattr(qmm, "define_input_output", None)
    if callable(define_io):
        try:
            G = define_io(G)
        except ValueError as exc:
            return None, (jsonify({"warning": f"Invalid model: {exc}"}), 400)

    return G, None


def matches_type(value, annotation):
    if annotation is inspect._empty:
        return True

    origin = get_origin(annotation)
    if origin is None:
        if isinstance(annotation, type):
            return isinstance(value, annotation)
        return False

    if origin is Union:
        return any(
            matches_type(value, arg)
            for arg in get_args(annotation)
            if arg is not type(None)
        )

    return isinstance(value, origin)


def coerce_value(value, annotation):
    if annotation is inspect._empty:
        return value

    origin = get_origin(annotation)
    args = get_args(annotation)

    if origin is Union:
        return coerce_union(value, args)

    if origin is list and args and isinstance(value, list):
        return [coerce_value(item, args[0]) for item in value]

    if origin is tuple and args and isinstance(value, (list, tuple)):
        return tuple(coerce_value(item, args[0]) for item in value)

    if origin is set and args and isinstance(value, (list, set, tuple)):
        return {coerce_value(item, args[0]) for item in value}

    if origin is dict and len(args) == 2 and isinstance(value, dict):
        key_type, val_type = args
        return {
            coerce_value(k, key_type): coerce_value(v, val_type)
            for k, v in value.items()
        }

    if origin is not None:
        return value

    if annotation is bool:
        return coerce_bool(value)

    if annotation is int:
        if isinstance(value, bool):
            return int(value)
        return int(value)

    if annotation is float:
        return float(value)

    if annotation is str:
        return str(value)

    return value


def coerce_union(value, args):
    if value is None and type(None) in args:
        return None

    for arg in args:
        if arg is type(None):
            continue
        if matches_type(value, arg):
            try:
                return coerce_value(value, arg)
            except (TypeError, ValueError):
                pass

    for arg in args:
        if arg is type(None):
            continue
        try:
            return coerce_value(value, arg)
        except (TypeError, ValueError):
            continue

    return value


def coerce_bool(value):
    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("true", "1", "yes", "y"):
            return True
        if lowered in ("false", "0", "no", "n"):
            return False

    if isinstance(value, (int, float)):
        return bool(value)

    raise ValueError(f"Invalid boolean value: {value!r}")


def build_call_kwargs(sig, payload, defaults=None):
    args = []
    kwargs = {}
    used = set()
    defaults = defaults or {}

    for param in sig.parameters.values():
        if param.name == "G":
            continue

        if param.kind == param.VAR_POSITIONAL:
            if param.name in payload:
                extra = payload[param.name]
                if not isinstance(extra, list):
                    return None, (
                        jsonify({"error": f"Argument {param.name} must be a list"}),
                        400,
                    )
                args.extend(extra)
                used.add(param.name)
            continue

        if param.kind == param.VAR_KEYWORD:
            extra = {
                k: v for k, v in payload.items() if k not in used and k != "graph"
            }
            kwargs.update(extra)
            continue

        if param.kind not in (param.POSITIONAL_ONLY, param.POSITIONAL_OR_KEYWORD, param.KEYWORD_ONLY):
            continue

        if param.name in payload:
            value = payload[param.name]
            used.add(param.name)
        elif param.name in defaults:
            value = defaults[param.name]
        elif param.default is not inspect._empty:
            value = param.default
        else:
            return None, (
                jsonify({"error": f"Missing required argument: {param.name}"}),
                400,
            )

        if param.name == "generator" and isinstance(value, str):
            generator = getattr(qmm_core, value, None)
            if not callable(generator):
                generator = getattr(qmm, value, None)
            if not callable(generator):
                return None, (
                    jsonify({"error": f"Unknown generator: {value}"}),
                    400,
                )
            value = generator

        try:
            kwargs[param.name] = coerce_value(value, param.annotation)
        except (TypeError, ValueError) as exc:
            return None, (
                jsonify({"error": f"Invalid value for {param.name}: {exc}"}),
                400,
            )

    return (args, kwargs), None


def html_response(df, index=True):
    html = df.to_html(
        index=index, classes="analysis-table", justify="left", border=0, na_rep=""
    )
    response = make_response(html)
    response.headers["Content-Type"] = "text/html"
    return response


def latex_response(result):
    import sympy as sp

    response = make_response(f"${sp.latex(result)}$")
    response.headers["Content-Type"] = "text/plain"
    return response


def format_result(result):
    import numpy as np
    import pandas as pd
    import sympy as sp

    if isinstance(result, Response):
        return result
    if isinstance(result, pd.DataFrame):
        return html_response(result)
    if isinstance(result, pd.Series):
        return html_response(result.to_frame())
    if isinstance(result, np.ndarray):
        return html_response(pd.DataFrame(result))
    if isinstance(result, (sp.MatrixBase, sp.Basic)):
        return latex_response(result)
    if isinstance(result, (dict, list, tuple)):
        return jsonify(result)
    return make_response(str(result))


def module_category(func):
    module = getattr(func, "__module__", "")
    if not module:
        return "GENERAL"
    return module.split(".")[-1].upper()


def sentence_case(value):
    text = value.replace("_", " ").strip()
    if not text:
        return text
    return text[0].upper() + text[1:].lower()


def json_safe(value):
    import numpy as np
    import sympy as sp

    if value is None:
        return None
    if isinstance(value, float) and np.isnan(value):
        return None
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, (sp.Basic, sp.MatrixBase)):
        return str(value)
    if callable(value):
        return getattr(value, "__name__", str(value))
    if isinstance(value, (set, tuple)):
        return list(value)
    return value


def docstring_info(func):
    doc = inspect.getdoc(func) or ""
    summary = ""
    lines = doc.splitlines()

    for line in lines:
        if line.strip():
            summary = line.strip()
            break

    arg_docs = {}
    current = None
    in_args = False

    for line in lines:
        stripped = line.strip()

        if stripped in ("Args:", "Arguments:"):
            in_args = True
            continue

        if not in_args:
            continue

        if not stripped:
            continue

        if stripped.endswith(":") and stripped[:-1] in (
            "Returns",
            "Raises",
            "Notes",
            "Examples",
        ):
            break

        if ":" in stripped:
            name_part, desc = stripped.split(":", 1)
            name = name_part.split("(", 1)[0].strip()
            arg_docs[name] = desc.strip()
            current = name
        elif current:
            arg_docs[current] = f"{arg_docs[current]} {stripped}"

    return summary, doc, arg_docs


def doc_url_for(func):
    module = getattr(func, "__module__", "")
    name = getattr(func, "__name__", "")
    if not module or not name:
        return None
    return f"{DOCS_BASE_URL}{module}.{name}"


def format_annotation(annotation):
    if annotation is inspect._empty:
        return None

    origin = get_origin(annotation)
    args = get_args(annotation)

    if origin is None:
        return getattr(annotation, "__name__", str(annotation))

    if origin is Union:
        return " | ".join(filter(None, (format_annotation(arg) for arg in args)))

    if origin is Literal:
        return "literal"

    if origin is list:
        inner = format_annotation(args[0]) if args else None
        return f"list[{inner}]" if inner else "list"

    if origin is tuple:
        inner = format_annotation(args[0]) if args else None
        return f"tuple[{inner}]" if inner else "tuple"

    if origin is set:
        inner = format_annotation(args[0]) if args else None
        return f"set[{inner}]" if inner else "set"

    if origin is dict:
        if len(args) == 2:
            return f"dict[{format_annotation(args[0])}, {format_annotation(args[1])}]"
        return "dict"

    if origin is type(None):
        return "None"

    if origin is inspect._empty:
        return None

    return str(annotation)


def literal_choices(annotation):
    if annotation is inspect._empty:
        return None

    origin = get_origin(annotation)

    if origin is Literal:
        return list(get_args(annotation))

    if origin is Union:
        choices = []
        for arg in get_args(annotation):
            if get_origin(arg) is Literal:
                choices.extend(get_args(arg))
        return choices or None

    return None


def bool_choices(annotation):
    if annotation is bool:
        return [True, False]

    origin = get_origin(annotation)
    if origin is Union and any(arg is bool for arg in get_args(annotation)):
        return [True, False]

    return None


def graph_options(payload):
    graph_data = payload.get("graph") if payload else None
    if not graph_data:
        return None

    G = qmm_core.import_digraph(graph_data, file_path=False)
    define_io = getattr(qmm, "define_input_output", None)
    if callable(define_io):
        try:
            G = define_io(G)
        except ValueError:
            pass

    state_nodes = qmm.get_nodes(G, "state")
    input_nodes = qmm.get_nodes(G, "input")
    output_nodes = qmm.get_nodes(G, "output")
    all_nodes = qmm.get_nodes(G, "all")

    return {
        "state_nodes": state_nodes,
        "input_nodes": input_nodes,
        "output_nodes": output_nodes,
        "all_nodes": all_nodes,
        "state_count": len(state_nodes),
        "all_count": len(all_nodes),
    }


def apply_graph_options(params, options):
    if not options:
        return params

    for param in params:
        choices_from = param.get("choices_from")
        if choices_from and not param.get("choices"):
            param["choices"] = options.get(choices_from)

        range_meta = param.get("range")
        if range_meta and "max_from" in range_meta:
            max_val = options.get(range_meta["max_from"])
            if isinstance(max_val, int):
                param["range"] = {**range_meta, "max": max_val}

    return params


def parameters_for(func, defaults=None):
    sig = inspect.signature(func)
    defaults = defaults or {}
    summary, doc, arg_docs = docstring_info(func)
    args = []

    if "G" in sig.parameters:
        args.append(
            {
                "key": "graph",
                "label": "Graph",
                "value": None,
                "type": "dict",
                "required": True,
                "description": arg_docs.get("G"),
            }
        )

    for param in sig.parameters.values():
        if param.name == "G":
            continue

        if param.kind == param.VAR_POSITIONAL:
            args.append(
                {
                    "key": param.name,
                    "label": param.name.replace("_", " ").title(),
                    "value": [],
                    "type": "list",
                    "required": False,
                    "description": arg_docs.get(param.name),
                    "choices": None,
                    "choices_from": None,
                    "range": None,
                }
            )
            continue

        if param.kind == param.VAR_KEYWORD:
            args.append(
                {
                    "key": param.name,
                    "label": param.name.replace("_", " ").title(),
                    "value": {},
                    "type": "dict",
                    "required": False,
                    "description": arg_docs.get(param.name),
                    "choices": None,
                    "choices_from": None,
                    "range": None,
                }
            )
            continue

        if param.kind not in (param.POSITIONAL_ONLY, param.POSITIONAL_OR_KEYWORD, param.KEYWORD_ONLY):
            continue

        default = None if param.default is inspect._empty else param.default
        if param.name in defaults:
            default = defaults[param.name]

        choices = literal_choices(param.annotation)
        if not choices:
            choices = bool_choices(param.annotation)

        choices_from = GRAPH_CHOICE_KEYS.get(param.name)
        range_meta = None

        if param.name == "level":
            min_level = LEVEL_RANGE_OVERRIDES.get(func.__name__, 0)
            range_meta = {"min": min_level, "max_from": "state_count", "step": 1}

        if param.name in ("t1", "t2"):
            range_meta = {"min": 0.5, "max": 1, "step": 0.01}

        args.append(
            {
                "key": param.name,
                "label": param.name.replace("_", " ").title(),
                "value": json_safe(default),
                "type": format_annotation(param.annotation),
                "required": param.default is inspect._empty and param.name not in defaults,
                "description": arg_docs.get(param.name),
                "choices": json_safe(choices) if choices else None,
                "choices_from": choices_from,
                "range": range_meta,
            }
        )

    return summary, doc, args


def create_endpoint_handler(func, name, needs_graph):
    sig = inspect.signature(func)

    def handler():
        payload = request.get_json(silent=True) or {}

        if needs_graph:
            G, error_response = build_graph(payload)
            if error_response:
                return error_response

        call_args, error_response = build_call_kwargs(
            sig,
            payload,
            defaults=ENDPOINT_DEFAULTS.get(name, {}),
        )
        if error_response:
            return error_response

        args, kwargs = call_args

        if needs_graph:
            result = func(G, *args, **kwargs)
        else:
            result = func(*args, **kwargs)

        return format_result(result)

    return handler


def register_endpoint(app, name, func):
    sig = inspect.signature(func)
    needs_graph = "G" in sig.parameters
    handler = create_endpoint_handler(func, name, needs_graph)
    handler.__name__ = f"{name}_endpoint"
    app.add_url_rule(f"/{name}", handler.__name__, handler, methods=["POST"])


def register_all_endpoints(app):
    for name in INCLUDED_FUNCTIONS:
        func = getattr(qmm, name, None)
        if not callable(func):
            continue

        try:
            inspect.signature(func)
        except (TypeError, ValueError):
            continue

        register_endpoint(app, name, func)


def create_app():
    app = Flask(__name__)
    if CORS:
        CORS(app)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.route("/endpoints", methods=["GET", "POST"])
    def list_endpoints():
        graph_opts = None
        if request.method == "POST":
            payload = request.get_json(silent=True) or {}
            graph_opts = graph_options(payload)
            if graph_opts is None:
                return jsonify({"error": "Graph data not provided"}), 400

        endpoints = []
        categories = []
        category_seen = set()

        for idx, name in enumerate(INCLUDED_FUNCTIONS):
            func = getattr(qmm, name, None)
            if not callable(func):
                continue

            try:
                inspect.signature(func)
            except (TypeError, ValueError):
                continue

            category = module_category(func)
            if category not in category_seen:
                categories.append(category)
                category_seen.add(category)

            summary, doc, params = parameters_for(
                func,
                defaults=ENDPOINT_DEFAULTS.get(name, {}),
            )
            params = apply_graph_options(params, graph_opts)
            description = doc or summary

            endpoints.append(
                {
                    "path": f"/{name}",
                    "methods": ["POST"],
                    "title": sentence_case(name),
                    "description": description,
                    "docstring": doc,
                    "category": category,
                    "doc_url": doc_url_for(func),
                    "optional_args": [
                        p for p in params if (not p["required"] or p["key"] in OPTIONAL_REQUIRED_KEYS)
                    ],
                    "parameters": params,
                    "order": idx,
                }
            )

        return jsonify({"endpoints": endpoints, "categories": categories})

    register_all_endpoints(app)
    return app


def main():
    app = create_app()
    host = os.environ.get("QMM_SERVER_HOST", "localhost")
    port = int(os.environ.get("QMM_SERVER_PORT", "3400"))
    print(f"Starting QMM server at http://{host}:{port}")
    app.run(host=host, port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
