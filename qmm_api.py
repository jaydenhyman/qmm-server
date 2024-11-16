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
    return html

@app.route('/interaction_matrix', methods=['POST'])
def interaction_matrix():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = np.array(qmm.create_matrix(G, form='signed')).astype(int)
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(result, index=nodes, columns=nodes)
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/sign_stability', methods=['POST'])
def sign_stability():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = qmm.sign_stability(G)
    df = pd.DataFrame(result)
    html = pandas_html(df, index=False)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/system_feedback', methods=['POST'])
def system_feedback():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    fb = qmm.feedback_metrics(G)
    fb.iloc[:, -1] = fb.iloc[:, -1].astype(float).round(2)
    html = pandas_html(fb, index=False)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/hurwitz_determinants', methods=['POST'])
def hurwitz_determinants():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    det = qmm.determinants_metrics(G)
    det.iloc[:, -1] = det.iloc[:, -1].astype(float).round(2)
    html = pandas_html(det, index=False)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/conditional_stability', methods=['POST'])
def conditional_stability():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    html = pandas_html(qmm.conditional_stability(G), index=False)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/simulation_stability', methods=['POST'])
def simulation_stability():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    n_sim = int(request.json.get('n_sim', 100))
    html = pandas_html(qmm.simulation_stability(G, n_sim), index=False)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/adjoint', methods=['POST'])
def adjoint():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    adj_matrix = qmm.adjoint_matrix(G, 'signed')
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(np.array(adj_matrix).astype(int))
    df.index = nodes
    df.columns = nodes
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/absolute_feedback', methods=['POST'])
def absolute_feedback():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    abs_feedback_matrix = qmm.absolute_feedback_matrix(G)
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(np.array(abs_feedback_matrix).astype(int))
    df.index = nodes
    df.columns = nodes
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/weighted_predictions', methods=['POST'])
def weighted_predictions():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    wmat = np.array(qmm.weighted_predictions_matrix(G,  as_nan=False, as_abs=True))
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(wmat).astype(float).round(2)
    df.index = nodes
    df.columns = nodes
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/sign_determinacy', methods=['POST'])
def sign_determinacy():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    method = request.json.get('method', 'average')
    pmat = np.array(qmm.sign_determinacy_matrix(G, method=method, as_nan=True, as_abs=True))
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(pmat).astype(float).round(2)
    df.index = nodes
    df.columns = nodes
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/predictions_sign_determinacy', methods=['POST'])
def predictions_sign_determinacy():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    t1 = float(request.json.get('t1', 0.8))
    t2 = float(request.json.get('t2', 1))
    method = request.json.get('method', 'average')
    predictions = np.array(qmm.sign_determinacy_matrix(G, method=method)).astype(float)
    nodes = qmm.get_nodes(G, 'state')
    predictions = qmm.table_of_predictions(predictions, t1=t1, t2=t2, index=nodes, columns=nodes)
    html = pandas_html(predictions)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/numerical_simulations', methods=['POST'])
def numerical_simulations():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    n_sim = int(request.json.get('n_sim', 10000))
    dist = request.json.get('dist', "uniform")
    smat = np.array(qmm.numerical_simulations(G, n_sim=n_sim, dist=dist))
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(smat).astype(float).round(2)
    df.index = nodes
    df.columns = nodes
    html = pandas_html(df, index=True)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/predictions_numerical_simulations', methods=['POST'])
def predictions_numerical_simulations():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    n_sim = int(request.json.get('n_sim', 10000))
    dist = request.json.get('dist', "uniform")
    t1 = float(request.json.get('t1', 0.8))
    t2 = float(request.json.get('t2', 1))
    predictions = np.array(qmm.numerical_simulations(G, n_sim=n_sim, dist=dist)).astype(float)
    nodes = qmm.get_nodes(G, 'state')
    df = qmm.table_of_predictions(predictions, t1=t1, t2=t2, index=nodes, columns=nodes)
    html = pandas_html(df, index=True)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/change_in_life_expectancy', methods=['POST'])
def change_in_life_expectancy():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    nodes = qmm.get_nodes(G, 'state')
    net_birth = qmm.net_life_expectancy_change(G, type='birth')
    net_death = qmm.net_life_expectancy_change(G, type='death')
    net_birth_df = pd.DataFrame(np.array(net_birth, dtype=int), index=nodes, columns=nodes)
    net_death_df = pd.DataFrame(np.array(net_death, dtype=int), index=nodes, columns=nodes)
    net_combined = qmm.compare_predictions(net_birth_df, net_death_df)
    net_combined.columns = nodes
    net_combined.index = nodes
    html = pandas_html(net_combined)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/absolute_feedback_life_expectancy', methods=['POST'])
def absolute_feedback_life_expectancy():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    nodes = qmm.get_nodes(G, 'state')
    abs_birth = qmm.absolute_life_expectancy_change(G, type='birth')
    abs_death = qmm.absolute_life_expectancy_change(G, type='death')
    abs_birth_df = pd.DataFrame(np.array(abs_birth, dtype=int), index=nodes, columns=nodes)
    abs_death_df = pd.DataFrame(np.array(abs_death, dtype=int), index=nodes, columns=nodes)
    abs_combined = qmm.compare_predictions(abs_birth_df, abs_death_df)
    abs_combined.columns = nodes
    abs_combined.index = nodes
    html = pandas_html(abs_combined)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/weighted_predictions_life_expectancy', methods=['POST'])
def weighted_predictions_life_expectancy():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    nodes = qmm.get_nodes(G, 'state')
    weighted_birth = qmm.weighted_predictions_life_expectancy(G, type='birth', as_nan=False, as_abs=True)
    weighted_death = qmm.weighted_predictions_life_expectancy(G, type='death', as_nan=False, as_abs=True)
    weighted_birth_df = pd.DataFrame(np.array(weighted_birth, dtype=float), index=nodes, columns=nodes).round(2)
    weighted_death_df = pd.DataFrame(np.array(weighted_death, dtype=float), index=nodes, columns=nodes).round(2)
    weighted_combined = qmm.compare_predictions(weighted_birth_df, weighted_death_df)
    weighted_combined.columns = nodes
    weighted_combined.index = nodes
    html = pandas_html(weighted_combined)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/predictions_life_expectancy', methods=['POST'])
def predictions_life_expectancy():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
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
    html = pandas_html(delta_le)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/net_structural_sensitivity', methods=['POST'])
def net_structural_sensitivity():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    level_str = request.json.get('level')
    level = int(level_str) if level_str and level_str.strip() else None
    net_sens = qmm.net_structural_sensitivity(G, level=level)
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(np.array(net_sens).astype(int))
    df.index = nodes
    df.columns = nodes
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/absolute_structural_sensitivity', methods=['POST'])
def absolute_structural_sensitivity():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    level_str = request.json.get('level')
    level = int(level_str) if level_str and level_str.strip() else None
    abs_sens = qmm.absolute_structural_sensitivity(G, level=level)
    nodes = qmm.get_nodes(G, 'state')
    df = pd.DataFrame(np.array(abs_sens).astype(int))
    df.index = nodes
    df.columns = nodes
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/weighted_structural_sensitivity', methods=['POST'])
def weighted_structural_sensitivity():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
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
    G = qmm.define_state_space(G)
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
    G = qmm.define_state_space(G)
    source = request.json.get('source')
    target = request.json.get('target')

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
    G = qmm.define_state_space(G)
    source = request.json.get('source')
    target = request.json.get('target')
    result = qmm.path_metrics(G, source=source, target=target)
    df = pd.DataFrame(result)
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/state_space_matrix', methods=['POST'])
def state_space_matrix():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    matrix_type = request.json.get('matrix_type', 'A')
    form = request.json.get('form', 'signed')
    result = qmm.create_matrix(G, form=form, matrix_type=matrix_type)
    
    if matrix_type == 'A':
        row_nodes = qmm.get_nodes(G, 'state')
        col_nodes = qmm.get_nodes(G, 'state')
    elif matrix_type == 'B':
        row_nodes = qmm.get_nodes(G, 'state')
        col_nodes = qmm.get_nodes(G, 'input')
    elif matrix_type == 'C':
        row_nodes = qmm.get_nodes(G, 'output')
        col_nodes = qmm.get_nodes(G, 'state')
    else:  # D
        row_nodes = qmm.get_nodes(G, 'output')
        col_nodes = qmm.get_nodes(G, 'input')
    
    if form == 'symbolic':
        response = make_response(f'${sp.latex(result)}$')
        response.headers['Content-Type'] = 'text/plain'
    else:
        df = pd.DataFrame(np.array(result).astype(int), 
                         index=row_nodes,
                         columns=col_nodes)
        html = pandas_html(df)
        response = make_response(html)
        response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/net_effects', methods=['POST'])
def net_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = qmm.net_effects(G)
    df = pd.DataFrame(np.array(result).astype(int),
                     index=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'output'),
                     columns=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'input'))
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/positive_effects', methods=['POST'])
def positive_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = qmm.positive_effects(G)
    df = pd.DataFrame(np.array(result).astype(int),
                     index=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'output'),
                     columns=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'input'))
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/negative_effects', methods=['POST'])
def negative_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = qmm.negative_effects(G)
    df = pd.DataFrame(np.array(result).astype(int),
                     index=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'output'),
                     columns=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'input'))
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/absolute_effects', methods=['POST'])
def absolute_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = qmm.absolute_effects(G)
    df = pd.DataFrame(np.array(result).astype(int),
                     index=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'output'),
                     columns=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'input'))
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/weighted_effects', methods=['POST'])
def weighted_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = qmm.weighted_effects(G)
    df = pd.DataFrame(np.array(result)).astype(float).round(2)
    df.index = qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'output')
    df.columns = qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'input')
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/sign_determinacy_effects', methods=['POST'])
def sign_determinacy_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = qmm.sign_determinacy_effects(G)
    df = pd.DataFrame(np.array(result)).astype(float).round(2)
    df.index = qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'output')
    df.columns = qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'input')
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/predictions_effects_sign_determinacy', methods=['POST'])
def predictions_effects_sign_determinacy():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    t1 = float(request.json.get('t1', 0.8))
    t2 = float(request.json.get('t2', 1))
    result = qmm.sign_determinacy_effects(G)
    df = qmm.table_of_predictions(result, t1=t1, t2=t2,
                                index=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'output'),
                                columns=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'input'))
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/simulation_effects', methods=['POST'])
def simulation_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    n_sim = int(request.json.get('n_sim', 10000))
    result = qmm.simulation_effects(G, n_sim=n_sim)
    df = pd.DataFrame(np.array(result)).astype(float).round(2)
    df.index = qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'output')
    df.columns = qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'input')
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/predictions_effects_simulations', methods=['POST'])
def predictions_effects_simulations():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    t1 = float(request.json.get('t1', 0.8))
    t2 = float(request.json.get('t2', 1))
    result = qmm.sign_determinacy_effects(G)
    df = qmm.table_of_predictions(result, t1=t1, t2=t2,
                                index=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'output'),
                                columns=qmm.get_nodes(G, 'state') + qmm.get_nodes(G, 'input'))
    html = pandas_html(df)
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html'
    return response

@app.route('/symbolic_interaction_matrix', methods=['POST'])
def symbolic_interaction_matrix():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = qmm.create_matrix(G, form='symbolic')
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

# Helper function to handle empty strings
def parse_optional_param(value):
    if value is None or value.strip() == '':
        return None
    return value

@app.route('/symbolic_adjoint_matrix', methods=['POST'])
def symbolic_adjoint_matrix():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    perturb = parse_optional_param(request.json.get('perturb'))
    result = qmm.adjoint_matrix(G, form='symbolic', perturb=perturb)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_birth_matrix', methods=['POST'])
def symbolic_birth_matrix():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    perturb = parse_optional_param(request.json.get('perturb'))
    result = qmm.life_expectancy_change(G, type='birth', perturb=perturb)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_death_matrix', methods=['POST'])
def symbolic_death_matrix():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    perturb = parse_optional_param(request.json.get('perturb'))
    result = qmm.life_expectancy_change(G, type='death', perturb=perturb)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_cycles', methods=['POST'])
def symbolic_cycles():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = qmm.get_cycles(G)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_paths', methods=['POST'])
def symbolic_paths():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    source = request.json.get('source')
    target = request.json.get('target')
    result = qmm.get_paths(G, source=source, target=target, form='symbolic')
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_complementary_feedback', methods=['POST'])
def symbolic_complementary_feedback():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    source = request.json.get('source')
    target = request.json.get('target')
    result = qmm.complementary_feedback(G, source=source, target=target, form='symbolic')
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_system_paths', methods=['POST'])
def symbolic_system_paths():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    source = request.json.get('source')
    target = request.json.get('target')
    result = qmm.system_paths(G, source=source, target=target, form='symbolic')
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_system_feedback', methods=['POST'])
def symbolic_system_feedback():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    level = parse_optional_param(request.json.get('level'))
    if level is not None:
        level = int(level)
    result = qmm.system_feedback(G, form='symbolic', level=level)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_hurwitz_determinants', methods=['POST'])
def symbolic_hurwitz_determinants():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    level = parse_optional_param(request.json.get('level'))
    if level is not None:
        level = int(level)
    result = qmm.hurwitz_determinants(G, form='symbolic', level=level)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_structural_sensitivity', methods=['POST'])
def symbolic_structural_sensitivity():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    level = parse_optional_param(request.json.get('level'))
    if level is not None:
        level = int(level)
    result = qmm.structural_sensitivity(G, level=level)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_state_space_matrix', methods=['POST'])
def symbolic_state_space_matrix():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    matrix_type = request.json.get('matrix_type', 'A')
    result = qmm.create_matrix(G, form='symbolic', matrix_type=matrix_type)
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
    return response

@app.route('/symbolic_cumulative_effects', methods=['POST'])
def symbolic_cumulative_effects():
    G = qmm.import_digraph(request.json.get('graph'), file_path=False)
    G = qmm.define_state_space(G)
    result = qmm.cumulative_effects(G, form='symbolic')
    response = make_response(f'${sp.latex(result)}$')
    response.headers['Content-Type'] = 'text/plain'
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
        'change_in_life_expectancy': [],
        'absolute_feedback_life_expectancy': [],
        'weighted_predictions_life_expectancy': [],
        'paths': [
            {'key': 'source', 'label': 'Source Node', 'value': None},
            {'key': 'target', 'label': 'Target Node', 'value': None},
        ],
        'path_metrics': [
            {'key': 'source', 'label': 'Source Node', 'value': None},
            {'key': 'target', 'label': 'Target Node', 'value': None}
        ],
        'state_space_matrix': [
            {'key': 'matrix_type', 'label': 'Matrix Type', 'value': 'A', 'options': ['A', 'B', 'C', 'D']},
        ],
        'cumulative_effects': [
            {'key': 'form', 'label': 'Form', 'value': 'signed', 'options': ['signed', 'symbolic', 'binary']}
        ],
        'predictions_effects_sign_determinacy': [
            {'key': 't1', 'label': 'Threshold 1', 'value': 0.8},
            {'key': 't2', 'label': 'Threshold 2', 'value': 1}
        ],
        'simulation_effects': [
            {'key': 'n_sim', 'label': 'Number of Simulations', 'value': 10000},
            {'key': 'dist', 'label': 'Distribution', 'value': 'uniform'}
        ],
        'predictions_effects_simulations': [
            {'key': 't1', 'label': 'Threshold 1', 'value': 0.8},
            {'key': 't2', 'label': 'Threshold 2', 'value': 1},
            {'key': 'n_sim', 'label': 'Number of Simulations', 'value': 10000},
            {'key': 'dist', 'label': 'Distribution', 'value': 'uniform'}
        ],
        'symbolic_adjoint_matrix': [
            {'key': 'perturb', 'label': 'Perturbed Node', 'value': None}
        ],
        'symbolic_birth_matrix': [
            {'key': 'perturb', 'label': 'Perturbed Node', 'value': None}
        ],
        'symbolic_death_matrix': [
            {'key': 'perturb', 'label': 'Perturbed Node', 'value': None}
        ],
        'symbolic_paths': [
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
        'symbolic_system_feedback': [
            {'key': 'level', 'label': 'Level', 'value': None, 'type': 'integer'}
        ],
        'symbolic_hurwitz_determinants': [
            {'key': 'level', 'label': 'Level', 'value': None, 'type': 'integer'}
        ],
        'symbolic_structural_sensitivity': [
            {'key': 'level', 'label': 'Level', 'value': None, 'type': 'integer'}
        ],
        'symbolic_state_space_matrix': [
            {'key': 'matrix_type', 'label': 'Matrix Type', 'value': 'A', 'options': ['A', 'B', 'C', 'D']}
        ]
    }
    return optional_arguments.get(endpoint, [])

if __name__ == '__main__':
    app.run(debug=True)