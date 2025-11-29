from flask import Flask, request, jsonify, make_response
from flask_cors import CORS
import qmm
import os
import numpy as np
import pandas as pd
import sympy as sp
from functools import wraps
pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_colwidth', None)
pd.set_option('display.width', None)
os.environ['MPLCONFIGDIR'] = '/tmp'

app = Flask(__name__)
CORS(app)

def import_model(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        graph_data = request.json.get('graph')
        if not graph_data:
            return jsonify({"error": "Graph data not provided in request body"}), 400
        
        G = qmm.import_digraph(graph_data, file_path=False)
        try:
            G = qmm.define_input_output(G)
        except ValueError as e:
            return jsonify({"warning": f"Invalid model: {e}"}), 400
        input_nodes = qmm.get_nodes(G, 'input')
        output_nodes = qmm.get_nodes(G, 'output')
        if input_nodes or output_nodes:
            return jsonify({"error": "Invalid model."}), 400
            
        return f(G, *args, **kwargs)
    return decorated_function

def html_response(df, index=True):
    html_table = df.to_html(
        index=index,
        classes='table is-striped is-hoverable is-bordered is-fullwidth',
        justify='left',
        border=0,
        na_rep='',
    )
    html = f"""
    <link href="https://cdn.jsdelivr.net/npm/bulma@0.9.4/css/bulma.min.css" rel="stylesheet">
    <style>
        html, body {{ height: 100%; margin: 0; padding: 0; }}
        .table-container {{ padding: 1rem; }}
        table {{ font-size: 0.8rem; }}
    </style>
    <div class="table-container">
        {html_table}
    </div>
    """
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/heading_model_structure', methods=['POST'])
def heading_model_structure():
    return '', 204

@app.route('/interaction_matrix', methods=['POST'])
@import_model
def interaction_matrix(G):
    result = np.array(qmm.create_matrix(G, form='signed')).astype(int)
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(result, index=nodes, columns=nodes)
    return html_response(df)

@app.route('/heading_qualitative_stability', methods=['POST'])
def heading_qualitative_stability():
    return '', 204

@app.route('/sign_stability', methods=['POST'])
@import_model
def sign_stability(G):
    result = qmm.sign_stability(G)
    df = pd.DataFrame(result)
    return html_response(df, index=False)

@app.route('/system_feedback', methods=['POST'])
@import_model
def system_feedback(G):
    fb = qmm.feedback_metrics(G)
    fb.iloc[:, -1] = fb.iloc[:, -1].astype(float).round(2)
    return html_response(fb, index=False)

@app.route('/hurwitz_determinants', methods=['POST'])
@import_model
def hurwitz_determinants(G):
    det = qmm.determinants_metrics(G)
    det.iloc[:, -1] = det.iloc[:, -1].astype(float).round(2)
    return html_response(det, index=False)

@app.route('/conditional_stability', methods=['POST'])
@import_model
def conditional_stability(G):
    return html_response(qmm.conditional_stability(G), index=False)

@app.route('/simulation_stability', methods=['POST'])
@import_model
def simulation_stability(G):
    n_sim = int(request.json.get('n_sim', 100))
    return html_response(qmm.simulation_stability(G, n_sim), index=False)

@app.route('/heading_press_perturbation', methods=['POST'])
def heading_press_perturbation():
    return '', 204

@app.route('/heading_change_in_abundance', methods=['POST'])
def heading_change_in_abundance():
    return '', 204

@app.route('/adjoint', methods=['POST'])
@import_model
def adjoint(G):
    adj_matrix = qmm.adjoint_matrix(G, 'signed')
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(np.array(adj_matrix).astype(int))
    df.index = nodes
    df.columns = nodes
    return html_response(df)

@app.route('/absolute_feedback', methods=['POST'])
@import_model
def absolute_feedback(G):
    abs_feedback_matrix = qmm.absolute_feedback_matrix(G)
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(np.array(abs_feedback_matrix).astype(int))
    df.index = nodes
    df.columns = nodes
    return html_response(df)

@app.route('/weighted_predictions', methods=['POST'])
@import_model
def weighted_predictions(G):
    wmat = np.array(qmm.weighted_predictions_matrix(G,  as_nan=False, as_abs=True))
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(wmat).astype(float).round(2)
    df.index = nodes
    df.columns = nodes
    return html_response(df)

@app.route('/sign_determinacy', methods=['POST'])
@import_model
def sign_determinacy(G):
    method = request.json.get('method', 'average')
    pmat = np.array(qmm.sign_determinacy_matrix(G, method=method, as_nan=True, as_abs=True))
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(pmat).astype(float).round(2)
    df.index = nodes
    df.columns = nodes
    return html_response(df)

@app.route('/numerical_simulations', methods=['POST'])
@import_model
def numerical_simulations(G):
    n_sim = int(request.json.get('n_sim', 10000))
    dist = request.json.get('dist', "uniform")
    smat = np.array(qmm.numerical_simulations(G, n_sim=n_sim, dist=dist, as_nan=True, as_abs=False, positive_only=False, match_adjoint=True))
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(smat).astype(float).round(2)
    df.index = nodes
    df.columns = nodes
    return html_response(df, index=True)

def get_color_from_proportion(proportion, thresholds=None):
    if thresholds is None:
        thresholds = [0, 0.05, 0.2, 0.8, 0.95, 1.0]
    
    colors = ['#995014', '#b99236', '#ffffbf', '#54b9d1', '#2778b7']
    
    if np.isnan(proportion):
        return '#e6e6e6'
    
    for i in range(len(thresholds) - 1):
        if thresholds[i] <= proportion < thresholds[i + 1]:
            return colors[i]
    
    return colors[-1]

@app.route('/numerical_simulations_json', methods=['POST'])
def numerical_simulations_json():
    graph_data = request.json.get('graph')
    if not graph_data:
        return jsonify({"error": "Graph data not provided in request body"}), 400
    
    G = qmm.import_digraph(graph_data, file_path=False)
    G = qmm.define_input_output(G)
    
    n_sim = int(request.json.get('n_sim', 10000))
    dist = request.json.get('dist', "uniform")
    perturb = request.json.get('perturb', None)
    sign = request.json.get('sign', '+')
    thresholds = request.json.get('thresholds', [0, 0.05, 0.2, 0.8, 0.95, 1.0])
    
    if not perturb:
        return jsonify({"error": "Perturb node not specified"}), 400
    
    state_nodes = qmm.get_nodes(G, 'state')
    input_nodes = qmm.get_nodes(G, 'input')
    output_nodes = qmm.get_nodes(G, 'output')
    all_nodes = state_nodes + input_nodes
    
    if perturb not in all_nodes:
        if str(perturb) in all_nodes:
            perturb = str(perturb)
        elif isinstance(perturb, str) and perturb.isdigit() and int(perturb) in all_nodes:
            perturb = int(perturb)
        else:
            return jsonify({"error": "Perturb node not found"}), 400
    
    perturb_str = f"{perturb}:{sign}"
    
    smat_sympy = qmm.posterior_predictions(G, perturb=perturb_str, observe="", n_sim=n_sim, dist=dist, positive_only=True)
    smat = sp.matrix2numpy(smat_sympy, dtype=float).flatten()
    
    nodes = state_nodes + output_nodes
    colors = {}
    for i, node_id in enumerate(nodes):
        proportion = smat[i]
        colors[node_id] = get_color_from_proportion(proportion, thresholds)
    
    return jsonify({
        'nodes': all_nodes + output_nodes,
        'colors': colors,
        'perturb': perturb
    })

@app.route('/heading_prediction_tables', methods=['POST'])
def heading_prediction_tables():
    return '', 204

@app.route('/predictions_sign_determinacy', methods=['POST'])
@import_model
def predictions_sign_determinacy(G):
    t1 = float(request.json.get('t1', 0.8))
    t2 = float(request.json.get('t2', 1))
    method = request.json.get('method', 'average')
    predictions = np.array(qmm.sign_determinacy_matrix(G, method=method)).astype(float)
    nodes = qmm.get_nodes(G, 'state')
    predictions = qmm.table_of_predictions(predictions, t1=t1, t2=t2, index=nodes, columns=nodes)
    return html_response(predictions)

@app.route('/predictions_numerical_simulations', methods=['POST'])
@import_model
def predictions_numerical_simulations(G):
    n_sim = int(request.json.get('n_sim', 10000))
    dist = request.json.get('dist', "uniform")
    t1 = float(request.json.get('t1', 0.8))
    t2 = float(request.json.get('t2', 1))
    predictions = np.array(qmm.numerical_simulations(G, n_sim=n_sim, dist=dist)).astype(float)
    nodes = qmm.get_nodes(G, 'state')
    df = qmm.table_of_predictions(predictions, t1=t1, t2=t2, index=nodes, columns=nodes)
    return html_response(df, index=True)

@app.route('/heading_change_in_life_expectancy', methods=['POST'])
def heading_change_in_life_expectancy():
    return '', 204

@app.route('/birth_matrix', methods=['POST'])
@import_model
def birth_matrix(G):
    nodes = qmm.get_nodes(G, 'state')
    matrix = qmm.birth_matrix(G, form='signed')
    df = pd.DataFrame(np.array(matrix).astype(int), index=nodes, columns=nodes)
    return html_response(df)

@app.route('/death_matrix', methods=['POST'])
@import_model
def death_matrix(G):
    nodes = qmm.get_nodes(G, 'state')
    matrix = qmm.death_matrix(G, form='signed')
    df = pd.DataFrame(np.array(matrix).astype(int), index=nodes, columns=nodes)
    return html_response(df)

@app.route('/net_life_expectancy_change_birth', methods=['POST'])
@import_model
def net_life_expectancy_change_birth(G):
    nodes = qmm.get_nodes(G, 'state')
    matrix = qmm.net_life_expectancy_change(G, type='birth')
    df = pd.DataFrame(np.array(matrix, dtype=int), index=nodes, columns=nodes)
    return html_response(df)

@app.route('/net_life_expectancy_change_death', methods=['POST'])
@import_model
def net_life_expectancy_change_death(G):
    nodes = qmm.get_nodes(G, 'state')
    matrix = qmm.net_life_expectancy_change(G, type='death')
    df = pd.DataFrame(np.array(matrix, dtype=int), index=nodes, columns=nodes)
    return html_response(df)

@app.route('/absolute_life_expectancy_change_birth', methods=['POST'])
@import_model
def absolute_life_expectancy_change_birth(G):
    nodes = qmm.get_nodes(G, 'state')
    matrix = qmm.absolute_life_expectancy_change(G, type='birth')
    df = pd.DataFrame(np.array(matrix, dtype=int), index=nodes, columns=nodes)
    return html_response(df)

@app.route('/absolute_life_expectancy_change_death', methods=['POST'])
@import_model
def absolute_life_expectancy_change_death(G):
    nodes = qmm.get_nodes(G, 'state')
    matrix = qmm.absolute_life_expectancy_change(G, type='death')
    df = pd.DataFrame(np.array(matrix, dtype=int), index=nodes, columns=nodes)
    return html_response(df)

@app.route('/weighted_predictions_life_expectancy_birth', methods=['POST'])
@import_model
def weighted_predictions_life_expectancy_birth(G):
    nodes = qmm.get_nodes(G, 'state')
    matrix = qmm.weighted_predictions_life_expectancy(G, type='birth', as_nan=False, as_abs=True)
    df = pd.DataFrame(np.array(matrix, dtype=float), index=nodes, columns=nodes).round(2)
    return html_response(df)

@app.route('/weighted_predictions_life_expectancy_death', methods=['POST'])
@import_model
def weighted_predictions_life_expectancy_death(G):
    nodes = qmm.get_nodes(G, 'state')
    matrix = qmm.weighted_predictions_life_expectancy(G, type='death', as_nan=False, as_abs=True)
    df = pd.DataFrame(np.array(matrix, dtype=float), index=nodes, columns=nodes).round(2)
    return html_response(df)

@app.route('/predictions_life_expectancy', methods=['POST'])
@import_model
def predictions_life_expectancy(G):
    t1 = float(request.json.get('t1', 0.5))
    t2 = float(request.json.get('t2', 1))
    birth_pred = qmm.weighted_predictions_life_expectancy(G, type='birth')
    death_pred = qmm.weighted_predictions_life_expectancy(G, type='death')
    birth_pred_np = np.array(birth_pred, dtype=float)
    death_pred_np = np.array(death_pred, dtype=float)
    nodes = qmm.get_nodes(G, 'state')
    bpred = qmm.table_of_predictions(birth_pred_np, t1=t1, t2=t2, index=nodes, columns=nodes)
    dpred = qmm.table_of_predictions(death_pred_np, t1=t1, t2=t2, index=nodes, columns=nodes)
    delta_le = qmm.compare_predictions(bpred, dpred)
    delta_le.columns = nodes
    delta_le.index = nodes
    return html_response(delta_le)

@app.route('/heading_system_feedback_paths', methods=['POST'])
def heading_system_feedback_paths():
    return '', 204

@app.route('/cycles', methods=['POST'])
@import_model
def cycles(G):
    try:
        cycles_df = qmm.cycles_table(G)
        return html_response(cycles_df)

    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@app.route('/paths', methods=['POST'])
@import_model
def paths(G):
    source = request.json.get('source')
    target = request.json.get('target')

    if (source is None or source == "") and (target is None or target == ""):
        return make_response("Enter source and target nodes", 400)

    try:
        paths_df = qmm.paths_table(G, source=source, target=target)

        if paths_df is None:
            return jsonify({"error": "No paths found between the specified source and target."}), 404

        return html_response(paths_df)

    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@app.route('/path_metrics', methods=['POST'])
@import_model
def path_metrics(G):
    source = request.json.get('source')
    target = request.json.get('target')

    if (source is None or source == "") and (target is None or target == ""):
        return make_response("Enter source and target nodes", 400)
        
    result = qmm.path_metrics(G, source=source, target=target)
    df = pd.DataFrame(result)
    return html_response(df)

@app.route('/heading_symbolic_analyses', methods=['POST'])
def heading_symbolic_analyses():
    return '', 204

@app.route('/heading_symbolic_model_structure', methods=['POST'])
def heading_symbolic_model_structure():
    return '', 204

@app.route('/symbolic_interaction_matrix', methods=['POST'])
@import_model
def symbolic_interaction_matrix(G):
    result = qmm.create_matrix(G, form='symbolic')
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_adjoint_matrix', methods=['POST'])
@import_model
def symbolic_adjoint_matrix(G):
    perturb = parse_optional_param(request.json.get('perturb'))
    result = qmm.adjoint_matrix(G, form='symbolic', perturb=perturb)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_life_expectancy_birth', methods=['POST'])
@import_model
def symbolic_life_expectancy_birth(G):
    perturb = parse_optional_param(request.json.get('perturb'))
    result = qmm.life_expectancy_change(G, type='birth', perturb=perturb)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_life_expectancy_death', methods=['POST'])
@import_model
def symbolic_life_expectancy_death(G):
    perturb = parse_optional_param(request.json.get('perturb'))
    result = qmm.life_expectancy_change(G, type='death', perturb=perturb)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/heading_symbolic_qualitative_stability', methods=['POST'])
def heading_symbolic_qualitative_stability():
    return '', 204

@app.route('/symbolic_system_feedback', methods=['POST'])
@import_model
def symbolic_system_feedback(G):
    level = parse_optional_param(request.json.get('level'))
    if level is not None:
        level = int(level)
    result = qmm.system_feedback(G, form='symbolic', level=level)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_hurwitz_determinants', methods=['POST'])
@import_model
def symbolic_hurwitz_determinants(G):
    if len(qmm.get_nodes(G, 'state')) >= 5:
        return make_response("System too large to analyse symbolic Hurwitz determinants.", 400)
    level = parse_optional_param(request.json.get('level'))
    if level is not None:
        level = int(level)
    result = qmm.hurwitz_determinants(G, form='symbolic', level=level)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/heading_symbolic_selected_input_response', methods=['POST'])
def heading_symbolic_selected_input_response():
    return '', 204

@app.route('/symbolic_paths', methods=['POST'])
@import_model
def symbolic_paths(G):
    source = request.json.get('source')
    target = request.json.get('target')
    if (source is None or source == "") and (target is None or target == ""):
        return make_response("Enter source and target nodes", 400)
    result = qmm.get_paths(G, source=source, target=target, form='symbolic')
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_complementary_feedback', methods=['POST'])
@import_model
def symbolic_complementary_feedback(G):
    source = request.json.get('source')
    target = request.json.get('target')
    if (source is None or source == "") and (target is None or target == ""):
        return make_response("Enter source and target nodes", 400)
    result = qmm.complementary_feedback(G, source=source, target=target, form='symbolic')
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_system_paths', methods=['POST'])
@import_model
def symbolic_system_paths(G):
    source = request.json.get('source')
    target = request.json.get('target')
    if (source is None or source == "") and (target is None or target == ""):
        return make_response("Enter source and target nodes", 400)
    result = qmm.system_paths(G, source=source, target=target, form='symbolic')
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/heading_extensions', methods=['POST'])
def heading_extensions():
    return '', 204

@app.route('/heading_structural_sensitivity', methods=['POST'])
def heading_structural_sensitivity():
    return '', 204

@app.route('/net_structural_sensitivity', methods=['POST'])
@import_model
def net_structural_sensitivity(G):
    level_str = request.json.get('level')
    level = int(level_str) if level_str and level_str.strip() else None
    net_sens = qmm.net_structural_sensitivity(G, level=level)
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(np.array(net_sens).astype(int))
    df.index = nodes
    df.columns = nodes
    return html_response(df)

@app.route('/absolute_structural_sensitivity', methods=['POST'])
@import_model
def absolute_structural_sensitivity(G):
    level_str = request.json.get('level')
    level = int(level_str) if level_str and level_str.strip() else None
    abs_sens = qmm.absolute_structural_sensitivity(G, level=level)
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(np.array(abs_sens).astype(int))
    df.index = nodes
    df.columns = nodes
    return html_response(df)

@app.route('/weighted_structural_sensitivity', methods=['POST'])
@import_model
def weighted_structural_sensitivity(G):
    level_str = request.json.get('level')
    level = int(level_str) if level_str and level_str.strip() else None
    weighted_sens = qmm.weighted_structural_sensitivity(G, level=level).evalf(2)
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(np.array(weighted_sens).astype(float))
    df.index = nodes
    df.columns = nodes
    return html_response(df)

@app.route('/symbolic_structural_sensitivity', methods=['POST'])
@import_model
def symbolic_structural_sensitivity(G):
    level = parse_optional_param(request.json.get('level'))
    if level is not None:
        level = int(level)
    result = qmm.structural_sensitivity(G, level=level)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

def parse_optional_param(value):
    if value is None or value.strip() == '':
        return None
    return value

@app.route('/endpoints', methods=['GET'])
def list_endpoints():
    output = []
    metadata_map = {item['path']: item for item in get_endpoint_metadata()}
    
    for rule in app.url_map.iter_rules():
        if rule.endpoint != 'static' and '<' not in rule.rule:
            endpoint_name = rule.endpoint
            path = rule.rule
            metadata = metadata_map.get(path, {})
            
            endpoint_info = {
                "path": path,
                "methods": list(rule.methods),
                "title": metadata.get("title", " ".join(word.capitalize() for word in endpoint_name.split('_'))),
                "variant": metadata.get("variant", "body1"),
                "pre": metadata.get("pre", ""),
                "optional_args": get_optional_args_for_endpoint(endpoint_name)
            }
            output.append(endpoint_info)
            
    return jsonify({"endpoints": output})

def get_endpoint_metadata():
    return [
        {
            "path": "/heading_model_structure",
            "title": "Model structure",
            "variant": "h5",
            "pre": "Definition of system structure from a signed digraph model."
        },
        {
            "path": "/interaction_matrix",
            "title": "Interaction matrix",
            "variant": "body1",
            "pre": "Qualitatively specified matrix $\\mathbf{A}$ detailing the sign ($+a_{ij}$, $-a_{ij}$, 0) of direct effects in a system of interacting variables. Each $a_{ij}$ element represents the per-capita rate at which a system variable affects another and corresponds to a link or edge in a signed digraph. Interpreted as the direct effect of variable $j$ on variable $i$, where matrix rows (columns) represent graph links entering (leaving) a variable. The sign structure of this matrix, or its corresponding signed digraph, is taken to represent system or model structure; qualitatively specified, it is identical to the Community or Jacobian matrix."
        },
        {
            "path": "/heading_qualitative_stability",
            "title": "Qualitative stability",
            "variant": "h5",
            "pre": "Qualitative analysis of system stability and conditional stability metrics."
        },
        {
            "path": "/sign_stability",
            "title": "Sign-stability conditions and tests",
            "variant": "body1",
            "pre": "Analysis of the sign structure of a system to determine whether it is sign stable or not, such that a quantitatively specified matrix that conforms to the system's structure will be stable no matter the magnitude or strength of the $a_{ij}$ interactions. A system that is determined to not be sign stable is not necessarily unstable, rather it may have a set of conditions where stability is possible based on the relative strength or weakness of specific interactions. Based on its sign structure, a system can be sign stable, conditionally stable, or sign unstable (i.e., no scope for stability under any circumstance)."
        },
        {
            "path": "/system_feedback",
            "title": "Weighted feedback",
            "variant": "body1",
            "pre": "A ratio of the net to the total or absolute number of feedback cycles for a given level of the system (e.g., given three positively signed feedback cycles and one that is negatively signed, there would be a net number of two divided by a total of four, and a weighted feedback value of 0.5). Higher levels of weighted feedback generally correspond to an increased potential for system stability. Low values of weighted feedback generally indicate excessive positive feedback a that level of the system, which can contribute to instability through unchecked growth or decay for system variables."
        },
        {
            "path": "/hurwitz_determinants",
            "title": "Weighted determinants",
            "variant": "body1",
            "pre": "Similar to weighted feedback, a ratio of the net to the total number of terms in calculation of Hurwitz determinants. Weighted determinant values are judged in relation to a threshold value for a system of the same size (i.e., model c-type system) and provide a metric to assess the relative balance of higher versus lower level system feedback. Weighted determinants greater than the standard for model c-type system have a higher scope for stability than those that are less than the standard, with the latter being prone to instability through undamped oscillations."
        },
        {
            "path": "/conditional_stability",
            "title": "Stability metrics and model class",
            "variant": "body1",
            "pre": "Summary of stability metrics and model classification. Class I models are prone to instability due to excessive positive feedback and class II models are prone to instability due to excessive higher level feedback (or conversely, insufficient lower level feedback)."
        },
        {
            "path": "/simulation_stability",
            "title": "Numerical simulation of matrix stability",
            "variant": "body1",
            "pre": "Summary of numerical simulations of matrices with interaction strengths randomly specified, with proportion of matrices that pass or fail Hurwitz criteria."
        },
        {
            "path": "/heading_press_perturbation",
            "title": "Press perturbation",
            "variant": "h5",
            "pre": "Qualitative analysis to predict changes in a system's equilibrium due to the sustained change of a parameter affecting a variable's rate of growth."
        },
        {
            "path": "/heading_change_in_abundance",
            "title": "Change in abundance",
            "variant": "h6",
            "pre": "Qualitative analysis to predict changes in the equilibrium abundance of system variables due to the sustained change in a parameter that affects a variable's rate of growth."
        },
        {
            "path": "/adjoint",
            "title": "Adjoint matrix",
            "variant": "body1",
            "pre": "Qualitative predictions of change in abundance due to positive input to a variable. An input to the system is read down columns and responses predictions across rows. By convention, results are presented for a positive input; for negative inputs the signs of the responses are switched (i.e., multiplied by -1). The numbers in the adjoint matrix elements are a count of the net number of direct and indirect effects in a response prediction. A zero is due to an equal number of positive and negative effects, or a complete absence of effects, in a response prediction."
        },
        {
            "path": "/absolute_feedback",
            "title": "Absolute feedback matrix",
            "variant": "body1",
            "pre": "The total number of direct and indirect effects, either positive or negative in sign, in a response prediction of the adjoint matrix."
        },
        {
            "path": "/weighted_predictions",
            "title": "Weighted-predictions matrix",
            "variant": "body1",
            "pre": "Ratio of the net to absolute number of effects in adjoint matrix predictions."
        },
        {
            "path": "/sign_determinacy",
            "title": "Probability sign determinacy",
            "variant": "body1",
            "pre": "Probability of sign determinacy of adjoint matrix predictions. Based on a standard set of numerical simulation results conditioned on the weighted prediction and absolute feedback matrices."
        },
        {
            "path": "/numerical_simulations",
            "title": "Numerical simulation results",
            "variant": "body1",
            "pre": "Proportion of predictions in numerical simulation matrices with same sign as adjoint matrix predictions."
        },
        {
            "path": "/heading_prediction_tables",
            "title": "Prediction tables",
            "variant": "h6",
            "pre": ""
        },
        {
            "path": "/predictions_sign_determinacy",
            "title": "Sign determinacy",
            "variant": "body1",
            "pre": "Qualitative response predictions for change in abundance based on level of probability chosen for ambiguous, likely and sign determined responses."
        },
        {
            "path": "/predictions_numerical_simulations",
            "title": "Numerical simulations",
            "variant": "body1",
            "pre": "Qualitative response predictions for change in abundance based on proportion of numerical simulations chosen for ambiguous, likely and sign determined responses."
        },
        {
            "path": "/predictions_comparison_abundance",
            "title": "Results comparison",
            "variant": "body1",
            "pre": "Comparison of qualitative response predictions for change in abundance from those derived from prediction weights and those derived from numerical simulations."
        },
        {
            "path": "/heading_change_in_life_expectancy",
            "title": "Change in life expectancy $\\Delta\\mathbf{E}$",
            "variant": "h6",
            "pre": "Qualitative analysis to predict changes in life expectancy of system variables due to the sustained change in a parameter that affects a variable's rate of growth."
        },
        {
            "path": "/birth_matrix",
            "title": "Birth matrix",
            "variant": "body1",
            "pre": "Matrix of positive elements of interaction matrix $\\mathbf{A}$ detailing rates of birth or immigration."
        },
        {
            "path": "/death_matrix",
            "title": "Death matrix",
            "variant": "body1",
            "pre": "Matrix of negative elements of interaction matrix $\\mathbf{A}$ detailing rates of death or emigration."
        },
        {
            "path": "/net_life_expectancy_change_birth",
            "title": "$\\Delta\\mathbf{E}^B$: birth input",
            "variant": "body1",
            "pre": "Qualitative predictions of change in life expectancy due to positive input resulting from a sustained change in a rate of birth or immigration. An input to the system is read down columns and responses predictions across rows. By convention, results are presented for a positive input (i.e., increase rate of birth); for negative inputs the signs of the responses are switched (i.e., multiplied by -1). The numbers in the $\\Delta\\mathbf{E}^B$ matrix elements are a count of the net number of direct and indirect effects in a response prediction. A zero is due to an equal number of positive and negative effects, or a complete absence of effects, in a response prediction."
        },
        {
            "path": "/net_life_expectancy_change_death",
            "title": "$\\Delta\\mathbf{E}^D$: death input",
            "variant": "body1",
            "pre": "Qualitative predictions of change in life expectancy due to positive input resulting from a sustained change in a rate of death or emigration. An input to the system is read down columns and responses predictions across rows. By convention, results are presented for a positive input (i.e., decreased rate of death); for negative inputs the signs of the responses are switched (i.e., multiplied by -1). The numbers in the $\\Delta\\mathbf{E}^D$ matrix elements are a count of the net number of direct and indirect effects in a response prediction. A zero is due to an equal number of positive and negative effects, or a complete absence of effects, in a response prediction."
        },
        {
            "path": "/absolute_life_expectancy_change_birth",
            "title": "Absolute $\\Delta\\mathbf{E}^B$: birth input",
            "variant": "body1",
            "pre": "The total or absolute number of direct and indirect effects, either positive or negative in sign, in a response prediction of the $\\Delta\\mathbf{E}^B$ matrix."
        },
        {
            "path": "/absolute_life_expectancy_change_death",
            "title": "Absolute $\\Delta\\mathbf{E}^D$: death input",
            "variant": "body1",
            "pre": "The total or absolute number of direct and indirect effects, either positive or negative in sign, in a response prediction of the $\\Delta\\mathbf{E}^D$ matrix."
        },
        {
            "path": "/weighted_predictions_life_expectancy_birth",
            "title": "$\\Delta\\mathbf{E}^B$ weighted-predictions: birth input",
            "variant": "body1",
            "pre": "Ratio of the net to absolute number of effects in $\\Delta\\mathbf{E}^B$ matrix predictions."
        },
        {
            "path": "/weighted_predictions_life_expectancy_death",
            "title": "$\\Delta\\mathbf{E}^D$ weighted-predictions: death input",
            "variant": "body1",
            "pre": "Ratio of the net to absolute number of effects in $\\Delta\\mathbf{E}^D$ matrix predictions"
        },
        {
            "path": "/predictions_life_expectancy",
            "title": "$\\Delta\\mathbf{E}^{B,D}$ prediction table",
            "variant": "body1",
            "pre": "Qualitative predictions for change in life expectancy due to a positive input to a system variable. Positive inputs to due to change in rates of birth or immigration (B), or rates of death or emigration (D) are distinguished along trace (i.e., $\\Delta\\mathbf{E}_{ij}^{B,D}$), with off-diagonal elements the same for either source of input."
        },
        {
            "path": "/heading_system_feedback_paths",
            "title": "System feedback and selected paths",
            "variant": "h6",
            "pre": "Detail of all conjunct feedback cycles of length 1 to $n$, and paths leading from selected input variable to selected response variable."
        },
        {
            "path": "/cycles",
            "title": "Conjunct feedback cycles",
            "variant": "body1",
            "pre": "Feedback cycles composed of cyclical conjunct links of length 1 to $n$."
        },
        {
            "path": "/paths",
            "title": "Paths",
            "variant": "body1",
            "pre": "Sequence of interactions or links leading from input variable $j$ to response variable $i$."
        },
        {
            "path": "/path_metrics",
            "title": "Paths and complements summary",
            "variant": "body1",
            "pre": "Summary of paths and complements for selected input and response variables."
        },
        {
            "path": "/heading_symbolic_analyses",
            "title": "Symbolic analyses",
            "variant": "h5",
            "pre": "Qualitative analyses with symbolic algebra."
        },
        {
            "path": "/heading_symbolic_model_structure",
            "title": "Model structure",
            "variant": "h6",
            "pre": ""
        },
        {
            "path": "/symbolic_interaction_matrix",
            "title": "Interaction matrix",
            "variant": "body1",
            "pre": "Qualitatively specified matrix $\\mathbf{A}$ detailing the sign ($+a_{ij}$, $-a_{ij}$, 0) of direct effects in a system of interacting variables. Each $a_{ij}$ element represents the per-capita rate at which a system variable affects another and corresponds to a link or edge in a signed digraph. Interpreted as the direct effect of variable $j$ on variable $i$, where matrix rows (columns) represent graph links entering (leaving) a variable. The sign structure of this matrix, or its corresponding signed digraph, is taken to represent system or model structure; qualitatively specified, it is identical to the Community or Jacobian matrix."
        },
        {
            "path": "/symbolic_birth_matrix",
            "title": "Birth matrix",
            "variant": "body1",
            "pre": "Matrix of positive elements of interaction matrix $\\mathbf{A}$ detailing rates of birth or immigration."
        },
        {
            "path": "/symbolic_death_matrix",
            "title": "Death matrix",
            "variant": "body1",
            "pre": "Matrix of negative elements of interaction matrix $\\mathbf{A}$ detailing rates of death or emigration."
        },
        {
            "path": "/heading_symbolic_qualitative_stability",
            "title": "Qualitative stability",
            "variant": "h6",
            "pre": ""
        },
        {
            "path": "/symbolic_system_feedback",
            "title": "System feedback",
            "variant": "body1",
            "pre": "Listing of feedback cycles of length 1 to $n$, composed of conjunct cycles and products of conjunct and disjunct cycles."
        },
        {
            "path": "/symbolic_hurwitz_determinants",
            "title": "Hurwitz determinants",
            "variant": "body1",
            "pre": "Listing of 1 to $n$ Hurwitz determinants."
        },
        {
            "path": "/symbolic_adjoint_matrix",
            "title": "Predicted change in abundance",
            "variant": "body1",
            "pre": "Adjoint matrix response predictions with direct and indirect effects details in symbolic algebra."
        },
        {
            "path": "/symbolic_life_expectancy_birth",
            "title": "$\\Delta\\mathbf{E}^B$: birth input",
            "variant": "body1",
            "pre": "Life expectancy (birth input) response predictions with direct and indirect effects details in symbolic algebra."
        },
        {
            "path": "/symbolic_life_expectancy_death",
            "title": "$\\Delta\\mathbf{E}^D$: death input",
            "variant": "body1",
            "pre": "Life expectancy (death input) response predictions with direct and indirect effects details in symbolic algebra."
        },
        {
            "path": "/heading_symbolic_selected_input_response",
            "title": "Selected input-response",
            "variant": "h6",
            "pre": ""
        },
        {
            "path": "/symbolic_paths",
            "title": "Paths",
            "variant": "body1",
            "pre": "Sequence of interactions or links leading from input variable $j$ to response variable $i$."
        },
        {
            "path": "/symbolic_complementary_feedback",
            "title": "Complements",
            "variant": "body1",
            "pre": "Listing of complementary subsystems, which are composed of variables not on the path from input variable $j$ to response variable $i$."
        },
        {
            "path": "/symbolic_system_paths",
            "title": "Path-complement products",
            "variant": "body1",
            "pre": "Path-complement products associated with the response of variable $i$ due to input to variable $j$."
        },
        {
            "path": "/heading_extensions",
            "title": "Extensions and experemental analyses",
            "variant": "h5",
            "pre": ""
        },
        {
            "path": "/heading_structural_sensitivity",
            "title": "Structural sensitivity",
            "variant": "h6",
            "pre": ""
        },
        {
            "path": "/net_structural_sensitivity",
            "title": "Net",
            "variant": "body1",
            "pre": ""
        },
        {
            "path": "/absolute_structural_sensitivity",
            "title": "Absolute",
            "variant": "body1",
            "pre": ""
        },
        {
            "path": "/weighted_structural_sensitivity",
            "title": "Weighted",
            "variant": "body1",
            "pre": ""
        },
        {
            "path": "/symbolic_structural_sensitivity",
            "title": "Stability/symbolic",
            "variant": "body1",
            "pre": ""
        },
    ]

def get_optional_args_for_endpoint(endpoint):
    # This function provides optional arguments for each endpoint
    # You can customize this as needed
    optional_arguments = {
        'simulation_stability': [{'key': 'n_sim', 'label': 'Number of Simulations', 'value': 10000}],
        'predictions_sign_determinacy': [
            {'key': 't1', 'label': 'Threshold 1', 'value': 0.8},
            {'key': 't2', 'label': 'Threshold 2', 'value': 1},
            {'key': 'method', 'label': 'Method', 'value': 'average'}
        ],
        'predictions_numerical_simulations': [
            {'key': 't1', 'label': 'Threshold 1', 'value': 0.8},
            {'key': 't2', 'label': 'Threshold 2', 'value': 1},
            {'key': 'n_sim', 'label': 'Number of Simulations', 'value': 10000},
            {'key': 'dist', 'label': 'Distribution', 'value': 'uniform'}
        ],
        'numerical_simulations': [
            {'key': 'n_sim', 'label': 'Number of Simulations', 'value': 10000},
            {'key': 'dist', 'label': 'Distribution', 'value': 'uniform'}
        ],
        'predictions_life_expectancy': [
            {'key': 't1', 'label': 'Threshold 1', 'value': 0.5},
            {'key': 't2', 'label': 'Threshold 2', 'value': 1}
        ],
        'sign_determinacy': [
            {'key': 'method', 'label': 'Method', 'value': 'average'}
        ],
        'net_structural_sensitivity': [
            {'key': 'level', 'label': 'Level', 'value': None, 'type': 'integer'}
        ],
        'absolute_structural_sensitivity': [
            {'key': 'level', 'label': 'Level', 'value': None, 'type': 'integer'}
        ],
        'weighted_structural_sensitivity': [
            {'key': 'level', 'label': 'Level', 'value': None, 'type': 'integer'}
        ],
        'symbolic_paths': [
            {'key': 'source', 'label': 'Source Node', 'value': None},
            {'key': 'target', 'label': 'Target Node', 'value': None},
        ],
        'paths': [
            {'key': 'source', 'label': 'Source Node', 'value': None},
            {'key': 'target', 'label': 'Target Node', 'value': None}
        ],
        'path_metrics': [
            {'key': 'source', 'label': 'Source Node', 'value': None},
            {'key': 'target', 'label': 'Target Node', 'value': None}
        ],
        'symbolic_complementary_feedback': [
            {'key': 'source', 'label': 'Source Node', 'value': None},
            {'key': 'target', 'label': 'Target Node', 'value': None}
        ],
        'symbolic_system_paths': [
            {'key': 'source', 'label': 'Source Node', 'value': None},
            {'key': 'target', 'label': 'Target Node', 'value': None}
        ],
        'symbolic_adjoint_matrix': [
            {'key': 'perturb', 'label': 'Perturbed Node', 'value': None}
        ],
        'symbolic_life_expectancy_birth': [
            {'key': 'perturb', 'label': 'Perturbed Node', 'value': None}
        ],
        'symbolic_life_expectancy_death': [
            {'key': 'perturb', 'label': 'Perturbed Node', 'value': None}
        ],
        'symbolic_system_feedback': [
            {'key': 'level', 'label': 'Level', 'value': None, 'type': 'integer'}
        ],
    }
    return optional_arguments.get(endpoint, [])

if __name__ == "__main__":
    app.run(host="localhost", port=3000, debug=True)