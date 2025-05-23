from flask import Flask, request, jsonify, make_response
from flask_cors import CORS
import qmm
import os
import numpy as np
import pandas as pd
import sympy as sp
pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_colwidth', None)
pd.set_option('display.width', None)
os.environ['MPLCONFIGDIR'] = '/tmp'

app = Flask(__name__)
CORS(app)

def pandas_html(df, index=True):
    html_table = df.to_html(
        index=index,
        classes='table table-hover table-bordered',
        justify='left',
        border=0,
        na_rep='',
    )
    html = f"""
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        html, body {{ height: 100%; margin: 0; padding: 0; }}
        .table-container {{ padding: 1rem; }}
        table {{ font-size: 0.8rem; }}
        .table-bordered {{ border-collapse: collapse; }}
    </style>
    <div class="table-container">
        {html_table}
    </div>
    """
    return html

@app.route('/', methods=['GET'])
def index():
    return jsonify({"message": "Welcome to QMM Server! Please use the /endpoints route to see available API calls."})

@app.route('/conditional_stability', methods=['POST'])
def conditional_stability():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    html = pandas_html(qmm.conditional_stability(G), index=False)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/simulation_stability', methods=['POST'])
def simulation_stability():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    
    n_sim = int(request.json.get('n_sim', 100))
    html = pandas_html(qmm.simulation_stability(G, n_sim), index=False)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/cumulative_effects', methods=['POST'])
def cumulative_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    cemat = np.array(qmm.cumulative_effects(G, form='signed')).astype(int)
    state_nodes = qmm.get_nodes(G, 'state')
    input_nodes = qmm.get_nodes(G, 'input')
    output_nodes = qmm.get_nodes(G, 'output')
    all_nodes = state_nodes + input_nodes
    all_rows = state_nodes + output_nodes
    df = pd.DataFrame(cemat, index=all_rows, columns=all_nodes)
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/absolute_effects', methods=['POST'])
def absolute_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    aemat = np.array(qmm.absolute_effects(G)).astype(int)
    state_nodes = qmm.get_nodes(G, 'state')
    input_nodes = qmm.get_nodes(G, 'input')
    output_nodes = qmm.get_nodes(G, 'output')
    all_nodes = state_nodes + input_nodes
    all_rows = state_nodes + output_nodes
    df = pd.DataFrame(aemat, index=all_rows, columns=all_nodes)
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/weighted_effects', methods=['POST'])
def weighted_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    wmat = np.array(qmm.weighted_effects(G)).astype(float)
    state_nodes = qmm.get_nodes(G, 'state')
    input_nodes = qmm.get_nodes(G, 'input')
    output_nodes = qmm.get_nodes(G, 'output')
    all_nodes = state_nodes + input_nodes
    all_rows = state_nodes + output_nodes
    df = pd.DataFrame(wmat, index=all_rows, columns=all_nodes)
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/sign_determinacy_effects', methods=['POST'])
def sign_determinacy_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    method = request.json.get('method', 'average')
    smat = np.array(qmm.sign_determinacy_effects(G, method=method)).astype(float)
    state_nodes = qmm.get_nodes(G, 'state')
    input_nodes = qmm.get_nodes(G, 'input')
    output_nodes = qmm.get_nodes(G, 'output')
    all_nodes = state_nodes + input_nodes
    all_rows = state_nodes + output_nodes
    df = pd.DataFrame(smat, index=all_rows, columns=all_nodes)
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/simulation_effects', methods=['POST'])
def simulation_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    n_sim = int(request.json.get('n_sim', 10000))
    dist = request.json.get('dist', 'uniform')
    positive_only = request.json.get('positive_only', False)
    smat = np.array(qmm.simulation_effects(G, n_sim=n_sim, dist=dist, positive_only=positive_only)).astype(float)
    state_nodes = qmm.get_nodes(G, 'state')
    input_nodes = qmm.get_nodes(G, 'input')
    output_nodes = qmm.get_nodes(G, 'output')
    all_nodes = state_nodes + input_nodes
    all_rows = state_nodes + output_nodes
    df = pd.DataFrame(smat, index=all_rows, columns=all_nodes)
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response


@app.route('/weighted_structural_sensitivity', methods=['POST'])
def weighted_structural_sensitivity():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    level_str = request.json.get('level')
    level = int(level_str) if level_str and level_str.strip() else None
    weighted_sens = qmm.weighted_structural_sensitivity(G, level=level).evalf(2)
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(np.array(weighted_sens).astype(float))
    df.index = nodes
    df.columns = nodes
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/cycles', methods=['POST'])
def cycles():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    try:
        cycles_df = qmm.cycles_table(G)
        html = pandas_html(cycles_df)
        response = make_response(html)
        response.headers['Content-Type'] = 'text/html'
        return response

    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@app.route('/paths', methods=['POST'])
def paths():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    source = request.json.get('source')
    target = request.json.get('target')

    # Check if both source and target are empty
    if (source is None or source == "") and (target is None or target == ""):
        response = make_response("Enter source and target nodes")
        response.headers['Content-Type'] = 'text/plain'
        return response, 400

    try:
        paths_df = qmm.paths_table(G, source=source, target=target)

        if paths_df is None:
            return jsonify({"error": "No paths found between the specified source and target."}), 404

        html = pandas_html(paths_df)
        response = make_response(html)
        response.headers['Content-Type'] = 'text/html'
        return response

    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@app.route('/path_metrics', methods=['POST'])
def path_metrics():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_input_output(G)
    source = request.json.get('source')
    target = request.json.get('target')
    
    # Check if both source and target are empty
    if (source is None or source == "") and (target is None or target == ""):
        response = make_response("Enter source and target nodes")
        response.headers['Content-Type'] = 'text/plain'
        return response, 400
        
    result = qmm.path_metrics(G, source=source, target=target)
    df = pd.DataFrame(result)
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/endpoints', methods=['GET'])
def list_endpoints():
    output = []
    for rule in app.url_map.iter_rules():
        if "<" not in rule.rule:
            endpoint_info = {
                "path": rule.rule,
                "methods": list(rule.methods),
                "optional_args": get_optional_args(rule.endpoint)
            }
            output.append(endpoint_info)
    return jsonify({"endpoints": output})

def get_optional_args(endpoint):
    optional_arguments = {
        'simulation_stability': [{'key': 'n_sim', 'label': 'Number of Simulations', 'value': 10000}],
        'weighted_structural_sensitivity': [
            {'key': 'level', 'label': 'Level', 'value': None, 'type': 'integer'}
        ],
        'paths': [
            {'key': 'source', 'label': 'Source Node', 'value': None},
            {'key': 'target', 'label': 'Target Node', 'value': None},
        ],
        'path_metrics': [
            {'key': 'source', 'label': 'Source Node', 'value': None},
            {'key': 'target', 'label': 'Target Node', 'value': None}
        ],
        'absolute_effects': [],
        'weighted_effects': [],
        'sign_determinacy_effects': [
            {'key': 'method', 'label': 'Method', 'value': 'average'}
        ],
        'simulation_effects': [
            {'key': 'n_sim', 'label': 'Number of Simulations', 'value': 10000},
            {'key': 'dist', 'label': 'Distribution', 'value': 'uniform'}
        ],
    }
    return optional_arguments.get(endpoint, [])

if __name__ == "__main__":
    app.run(host="localhost", port=5050, debug=True)