# Rapport de validation

## Environnement et périmètre

Exécution réelle dans un environnement Linux Python 3.13, NumPy, SciPy, pandas, Plotly et pytest présents. Pas de Streamlit installé ; `pip install streamlit CoolProp` a échoué par défaut de résolution DNS. Aucun lancement serveur ni test visuel Streamlit/Windows n'a donc été effectué. Le moteur n'utilise pas CoolProp. `python -m py_compile app.py cycle_rankine.py visuals.py analysis_tools.py extract_reference.py` : réussi. `python -m pytest -q` : **19 tests réussis**, trace `tests/execution.txt`. DWSIM n'a pas été relancé : les valeurs de comparaison proviennent du fichier sauvegardé.

## Cas exécutés

| Entrée / commande Python | Résultat réel | Critère / conclusion |
|---|---|---|
| `simuler()` | Wnet 31,690715 kW ; η 2,484476 % ; ΔT min +2,931593 K ; résidu 0 kW | 31,69 ±0,03 kW, 2,485 ±0,005 point : PASS |
| `simuler(scenario='Eau profonde pure')` | Wnet 31,690715 kW théorique ; sortie profonde 13,376331 °C ; ΔT min HX-3 −3,401374 K | −3,35 ±0,10 K et non réalisable : PASS |
| `simuler(m_nh3=0.5)` | 15,845358 kW ; 2,484476 % ; surface sortie 24,217068 °C ; profondeur 6,021682 °C ; ΔT min +3,953275 K | puissance divisée par deux, températures changées : PASS |
| `simuler(m_nh3=0)` | ValueError : Débit NH₃ : valeur attendue entre 0.05 et 5.0 kg/s. | entrée rejetée : PASS |

DWSIM sauvegardé : Wt 32,21003661 kW ; Wp 0,51675488 kW ; net 31,69328173 kW ; η 2,48472260 % ; Qévap 1275,52595681 kW ; Qcond 1243,83278062 kW ; résidu −0,00010555 kW (légère incohérence numérique des valeurs archivées). Le Python retourne respectivement 32,20747012 ; 0,51675488 ; 31,69071524 ; 2,48447647 % ; 1275,54901721 ; 1243,85830196 ; 0. La différence de puissance nette est −0,00256649 kW (−0,0081 %). Le contrôle des écarts terminaux DWSIM est recalculé à partir des températures archivées ; il ne s'agit pas du champ MITA.

Les tests incluent : fermeture analytique du recyclage, fraction vapeur turbine, titre indéfini du liquide comprimé, cinq entrées invalides (dont NaN), variation individuelle des huit autres champs, balayage avec points réalisables et irréalisables, construction et sérialisation des trois figures Plotly, extraction XML, avertissements sur extrapolation du mélange et incohérence entropique de la pompe. Ces tests numériques ne prouvent ni la validité du modèle à toutes les entrées ni la faisabilité d'un échangeur dimensionné. La masse volumique de pompe et les Cp auxiliaires sont issus du point DWSIM : accord local, non validation indépendante. L'écart pure water de 0,0514 K à la cible est assumé, non masqué par un ajustement supplémentaire de la capacité thermique.
