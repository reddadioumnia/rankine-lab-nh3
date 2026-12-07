# Rankine Lab · NH₃

Application d'étude thermodynamique OTEC en français : Streamlit + Plotly, moteur Python indépendant. Les calculs sont effectués à la demande par Peng–Robinson, sans interpolation de résultats DWSIM précalculés (sauf constantes de modèle explicites et comparaison). Étude pédagogique/ingénierie préliminaire, pas un outil de certification ou de dimensionnement.

## 1. Installation Windows / VS Code

1. Extraire le ZIP dans un dossier local, par exemple `C:\Users\VotreNom\Documents\rankine_app`.
2. Installer Python **3.11 ou 3.12 64 bits** depuis https://www.python.org/downloads/windows/ (cocher Add Python to PATH), puis VS Code et son extension Python. Ouvrir le dossier extrait via Fichier → Ouvrir le dossier. Ouvrir un terminal PowerShell dans le dossier contenant `app.py`.
3. Exécuter :

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Si Python 3.11 est installé plutôt que 3.12, remplacer `py -3.12` par `py -3.11`. L'utilisation du chemin direct vers Python ne nécessite pas l'activation PowerShell. Si vous souhaitez utiliser l'environnement activé, et que votre politique locale l'autorise :

```powershell
.\.venv\Scripts\Activate.ps1
python -m streamlit run app.py
```

Ouvrir **http://localhost:8501** dans le navigateur. Le serveur reste dans le terminal ; Ctrl+C l'arrête. Dans VS Code, Ctrl+Shift+P → Python: Select Interpreter → `.venv\Scripts\python.exe`. Aucun DWSIM, CoolProp ou programme externe n'est requis pour le moteur. Internet est nécessaire lors de l'installation des dépendances, mais pas pour le calcul local. Ne pas modifier les politiques de sécurité d'un poste géré : si installation ou terminal sont bloqués, demander au service informatique.

## 2. Utilisation

- **Simulation** : modifier les paramètres, choisir un scénario et cliquer sur Simuler. La vue conserve le dernier calcul et signale les modifications en attente. Restaurer le cas DWSIM remet les valeurs nominales et relance le calcul. Inspecter les équipements/courants via la liste à droite du schéma. Exporter entrées, états et résultats CSV.
- **Comparaison** : compare le dernier résultat au fichier DWSIM archivé, avec écarts absolus et relatifs quand pertinents. Pour une vraie comparaison nominale, restaurer d'abord la référence DWSIM.
- **Sensibilité** : le dernier calcul est la base ; sélectionner un champ, une plage et 2–100 points ; choisir l'indicateur. Rouge = écart terminal non positif, orange = extrapolation ou incohérence signalée, erreurs sans ordinate numérique listées dans le tableau. Export CSV.
- **Hypothèses** : modèle, données sources, domaines conseillés et limites ; téléchargements du rapport et du flowsheet.

## 3. Organisation

```text
rankine_app/
  app.py                 Interface Streamlit uniquement
  cycle_rankine.py       Équation PR, flashs, bilans, validation
  visuals.py             Schéma, T-s, graphiques Plotly
  analysis_tools.py      Balayage paramétrique
  extract_reference.py   Extraction XML archivé -> JSON et CSV
  MODELE.md              Analyse des sources et hypothèses
  VALIDATION.md          Rapport de validation numérique
  requirements.txt       Dépendances
  pytest.ini             Configuration des tests
  tests/test_cycle.py    Tests automatisés
  tests/execution.txt    Trace des tests exécutés
  .streamlit/config.toml Thème
  source/                Fichiers DWSIM et rapport originaux + extractions
```

Pour vérifier/régénérer les extractions depuis la source originale : `python extract_reference.py` (avec l'environnement activé). Pour appeler le moteur hors interface :

```python
from cycle_rankine import simuler
r = simuler(m_nh3=0.5, scenario='Eau profonde pure')
print(r['net_kW'], r['min_gap_K'], r['feasible'])
```

## 4. Publication (lien partageable)

Créer un dépôt GitHub, y déposer le contenu du dossier extrait (avec `app.py` à la racine, `requirements.txt`, `source/`, `MODELE.md`, les modules Python et `.streamlit/`). Ne pas publier `.venv`, les caches ni des données confidentielles. Conserver les attributions et obligations de licence FOSSEE. Sur https://share.streamlit.io/ se connecter avec GitHub, sélectionner Create app / Deploy from GitHub, choisir le dépôt et la branche, spécifier `app.py` et déployer. Choisir une version Python compatible si le service propose ce réglage. L'adresse `https://…streamlit.app` générée par le service est le lien partageable. L'URL locale localhost n'est pas partageable sur Internet. Les modalités de déploiement et l'accès peuvent varier selon le service et les droits du dépôt. Aucun déploiement public n'a été effectué ici.

## 5. Validation et limitations

Voir `VALIDATION.md` et `MODELE.md`. Le ZIP source ne contenait pas de code Python ni de CSV ; le calcul a été reconstruit et les CSV générés depuis le DWXMZ. Le modèle hybride retrouve localement les résultats DWSIM. La variante eau profonde pure donne un écart terminal négatif, malgré une puissance de boucle théorique identique. Les bornes ne garantissent pas la faisabilité d'un procédé. DWSIM n'a pas été relancé. Le moteur, les exports de référence, le balayage, les objets Plotly et la syntaxe Python ont été testés ; le serveur Streamlit et l'affichage navigateur n'ont pas pu être exécutés dans l'environnement de livraison (dépendance absente et réseau pip indisponible). Windows n'a pas été testé directement.
