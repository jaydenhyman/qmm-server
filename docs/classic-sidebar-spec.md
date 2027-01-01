# Classic analysis sidebar checklist

What the original analysis sidebar does, and whether the marimo notebook `qmm_server/sidebar.py` does the same.

The original is the Analysis tab of digraph-builder at `5a6d407` with qmm-server 0.1.6 at `788ccf5`, which uses qmm-core 0.4.14. Ticked items match it. Unticked items differ, and the note says how.

## The list

- [x] 52 sections in the original order: 13 headings and 39 analyses, all closed at first.
- [x] Every title, description, text size and formula, including the spelling "experemental".
- [x] Results are calculated when a section opens, from the model on the canvas at that moment.
- [x] Changing the canvas changes nothing in the sidebar until you refresh.
- [x] Each analysis has its own refresh icon and a full screen icon.
- [x] **Collapse All** and **Refresh All** at the end of the list.
- [x] No plots and no export. The original has neither.
- [ ] Opening a heading sends no request. In the original it calls the server and ignores the answer.

## Full screen view

- [x] Titled from the name of the analysis, for example "Interaction Matrix".
- [x] Same description, result and settings, with a refresh icon and **Close**.
- [x] A setting changed in this view stays changed in the sidebar.
- [ ] It fills the whole window in the Digraph Builder that comes with `qmm-server`, but the list of sections shows behind it in place of the canvas. In a Digraph Builder without `allow="fullscreen"` on the notebook's frame, it fills only the sidebar.

## Results

- [x] Tables with the original striped and bordered style, and symbolic results as formulas.
- [ ] Every table has a small copy button above its top right corner. The original has none, and this is a deliberate addition. It copies the table with its headers and row names, as shown and with the same rounding, with tabs between the cells, for pasting into Excel, Google Sheets or Word. "Copied" shows for a moment. The table itself looks the same.
- [x] A spinner during the calculation.
- [x] A message for six seconds when a calculation can't be reached: "Error fetching result for /adjoint: Failed to fetch".
- [x] A model with inputs or outputs shows the same "Invalid model." text.
- [x] "Enter source and target nodes", the size limit for symbolic Hurwitz determinants and server errors show as blank. The original sends these messages but never displays them.
- [x] Numerical simulations never finish for a model that can't be stable, as in the original. Stop the notebook to end one.
- [ ] Two numerical simulations that run together each give the same numbers as when they run alone. In the original they disturb each other, so the numbers change from run to run.
- [ ] Descriptions are in the sans serif font from the start. The original shows them in Times until the first table loads.
- [ ] Error text such as "Invalid model." is in a grey box from the start. The original shows it on white until the first table loads.
- [ ] Some formulas differ in size by less than a pixel.

The numerical simulation of matrix stability has no fixed seed in the original or here, so its percentages vary slightly between runs in both.

## Around the list

- [x] **Copy to clipboard** stays in the toolbar beside New, Open and Save. It copies the model as Python text, in the same format as the original: `A = [[...]]`, then `labels = [...]` on the next line. Rows are the variables that a link points to and columns are the ones it comes from. A triangle is 1, a circle is -1 and no link is 0. Browsers allow this only on a secure address, which `localhost` is. Opened from another computer, the button does nothing, as in the original.
- [ ] The notebook menu in Digraph Builder replaces the server menu, its "+" and delete icons, and the "Add a New Server" window. There is no server to choose.
- [ ] Beside that menu are buttons to open, save and close a notebook of your own. The original has none.
- [ ] Digraph Builder opens the sidebar at its current width, 500 pixels, and not the original 420. You can still drag it.
- [ ] The Meta, Nodes and Links tabs and the canvas belong to Digraph Builder, and look as they do in the version you use.
- [ ] Opened by itself, the notebook has an **Open model** button that the original lacks. It reads a model saved from Digraph Builder.
- [x] With `qmm-server`, the sidebar works without an internet connection after the first start. Opened by itself, it needs one to load React, MUI, MathJax and Bulma.

## Sections

A heading has no calculation. Defaults are in brackets, and "empty" means the box starts empty.

| Section | Name | Settings |
| --- | --- | --- |
| **Model structure** | | |
| Interaction matrix | `interaction_matrix` |  |
| **Qualitative stability** | | |
| Sign-stability conditions and tests | `sign_stability` |  |
| Weighted feedback | `system_feedback` |  |
| Weighted determinants | `hurwitz_determinants` |  |
| Stability metrics and model class | `conditional_stability` |  |
| Numerical simulation of matrix stability | `simulation_stability` | Number of Simulations (10000) |
| **Press perturbation** | | |
| **Change in abundance** | | |
| Adjoint matrix | `adjoint` |  |
| Absolute feedback matrix | `absolute_feedback` |  |
| Weighted-predictions matrix | `weighted_predictions` |  |
| Probability sign determinacy | `sign_determinacy` | Method (average) |
| Numerical simulation results | `numerical_simulations` | Number of Simulations (10000), Distribution (uniform) |
| **Prediction tables** | | |
| Weighted-predictions | `predictions_weighted_predictions` | Threshold 1 (0.5), Threshold 2 (1) |
| Sign determinacy | `predictions_sign_determinacy` | Threshold 1 (0.8), Threshold 2 (1), Method (average) |
| Numerical simulations | `predictions_numerical_simulations` | Threshold 1 (0.8), Threshold 2 (1), Number of Simulations (10000), Distribution (uniform) |
| **Change in life expectancy $\Delta\mathbf{E}$** | | |
| Birth matrix | `birth_matrix` |  |
| Death matrix | `death_matrix` |  |
| $\Delta\mathbf{E}^B$: birth input | `net_life_expectancy_change_birth` |  |
| $\Delta\mathbf{E}^D$: death input | `net_life_expectancy_change_death` |  |
| Absolute $\Delta\mathbf{E}^B$: birth input | `absolute_life_expectancy_change_birth` |  |
| Absolute $\Delta\mathbf{E}^D$: death input | `absolute_life_expectancy_change_death` |  |
| $\Delta\mathbf{E}^B$ weighted-predictions: birth input | `weighted_predictions_life_expectancy_birth` |  |
| $\Delta\mathbf{E}^D$ weighted-predictions: death input | `weighted_predictions_life_expectancy_death` |  |
| $\Delta\mathbf{E}^{B,D}$ prediction table | `predictions_life_expectancy` | Threshold 1 (0.5), Threshold 2 (1) |
| **System feedback and selected paths** | | |
| Conjunct feedback cycles | `cycles` |  |
| Paths | `paths` | Source Node (empty), Target Node (empty) |
| Paths and complements summary | `path_metrics` | Source Node (empty), Target Node (empty) |
| **Symbolic analyses** | | |
| **Model structure** | | |
| Interaction matrix | `symbolic_interaction_matrix` |  |
| Predicted change in abundance | `symbolic_adjoint_matrix` | Perturbed Node (empty) |
| $\Delta\mathbf{E}^B$: birth input | `symbolic_life_expectancy_birth` | Perturbed Node (empty) |
| $\Delta\mathbf{E}^D$: death input | `symbolic_life_expectancy_death` | Perturbed Node (empty) |
| **Qualitative stability** | | |
| System feedback | `symbolic_system_feedback` | Level (empty) |
| Hurwitz determinants | `symbolic_hurwitz_determinants` |  |
| **Selected input-response** | | |
| Paths | `symbolic_paths` | Source Node (empty), Target Node (empty) |
| Complements | `symbolic_complementary_feedback` | Source Node (empty), Target Node (empty) |
| Path-complement products | `symbolic_system_paths` | Source Node (empty), Target Node (empty) |
| **Extensions and experemental analyses** | | |
| **Structural sensitivity** | | |
| Net | `net_structural_sensitivity` | Level (empty) |
| Absolute | `absolute_structural_sensitivity` | Level (empty) |
| Weighted | `weighted_structural_sensitivity` | Level (empty) |
| Stability/symbolic | `symbolic_structural_sensitivity` |  |

The original also describes three analyses that it never shows, because the server has no address for them: `predictions_comparison_abundance`, `symbolic_birth_matrix` and `symbolic_death_matrix`. They are left out here too.

## How this was checked

- `tests/test_parity.py` runs the original server beside the notebook and compares every analysis on nine small models, and a selection on an eight variable mesocosm. It also covers changed settings, source and target nodes, and the default 10,000 simulations. Every result matches character for character. For the unseeded stability simulation the test sets the same seed in both.
- Four comparisons are skipped: the two analyses that use numerical simulations, on two models that can never be stable. They don't finish in either version.
- Every section was opened in both sidebars for the snowshoe hare and fishery models. The text was the same, apart from the unseeded simulation (22.06% and 22.07%).
- Before the copy buttons were added, 28 of the 52 sections for the snowshoe hare model were the same pixel for pixel. The rest differed in formula size by less than a pixel, or in the simulated percentages. The buttons moved nothing in the five sections that were measured again.
- `tests/test_server.py` checks the command: the free port, the folder limit, requests from other sites and computers, opening, saving and closing a notebook, and that nothing keeps running afterwards.
- The installed package was used in a browser that could reach only this server. The sidebar and its formulas showed, and a notebook could be saved, opened, changed, saved again and closed.
- All 29 tables were copied in Chromium and matched what the page showed. Five of them, with and without full screen, were also copied in Firefox and in WebKit, the engine of Safari. Pasting into Excel, Google Sheets and Word wasn't checked.
- Everything else was checked in Chromium on a Mac. Not checked in Safari itself or on Windows. The window for choosing a folder wasn't checked on a real screen. Typing the folder was.
