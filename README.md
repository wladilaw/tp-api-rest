# TP API REST

Cette API FastAPI gère les conteneurs Docker qui portent le label `adminapi.managed=true`. Elle met à jour leur état dans le cluster `docker-local` de NetBox. Un conteneur sans ce label reste invisible pour l'API.

## Installation

Démarrer Docker Desktop et ouvrir un terminal à la racine du dépôt. Utiliser Python 3.12.

### macOS ou Linux

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
```

### Windows avec PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

## Démarrage

Conserver les adresses de `.env.example` dans `.env` pour un lancement sur la machine du TP. Docker Compose fournit les adresses internes au conteneur de l'API.

Renseigner `API_TOKEN_ADMIN`, `API_TOKEN_READER` et `WEBHOOK_SECRET` avec trois valeurs différentes. Exécuter cette commande une fois par valeur et garder les secrets dans le fichier local `.env`.

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Démarrer les services et télécharger les trois images autorisées. Le premier démarrage de NetBox peut prendre plusieurs minutes.

```bash
docker compose up -d --wait --wait-timeout 600 docker-api netbox
docker pull nginx:alpine
docker pull redis:alpine
docker pull httpd:alpine
```

Se connecter à [NetBox](http://127.0.0.1:8080) avec le compte de démonstration du TP (`admin` / `admin`). Créer un jeton avec le droit d'écriture. Copier sa valeur complète, au format `nbt_<clé>.<token>`, dans `NETBOX_TOKEN`, puis lancer l'API.

```bash
docker compose up -d --build api
docker compose ps
```

Ouvrir [la route de santé](http://127.0.0.1:8000/health) pour vérifier que l'API renvoie `{"status":"ok"}`. Les neuf opérations sont décrites dans [Swagger UI](http://127.0.0.1:8000/docs) et [OpenAPI](http://127.0.0.1:8000/openapi.json).

Pour travailler sur `main.py` avec rechargement automatique, libérer d'abord le port 8000 en arrêtant uniquement le conteneur de l'API.

```bash
docker compose stop api
python -m uvicorn main:app --reload --env-file .env --host 127.0.0.1 --port 8000
```

## Accès et supervision

| Route | Accès |
| --- | --- |
| `GET /health`, `GET /metrics`, `GET /docs`, `GET /openapi.json` | Public |
| Lecture de `/containers` et du détail | Jeton lecteur ou admin dans `Authorization: Bearer <token>` |
| Création, arrêt, démarrage et suppression | Jeton admin |
| `POST /webhooks/alerts` | En-tête `X-Webhook-Secret` |

[Les métriques](http://127.0.0.1:8000/metrics) sont exposées en texte brut au format Prometheus.

- La jauge `adminapi_containers{state="running"}` compte les conteneurs gérés en cours d'exécution. La série `state="exited"` compte ceux qui sont arrêtés. Chaque lecture interroge Docker.
- Le compteur `adminapi_remediations_total` augmente quand le webhook redémarre réellement un conteneur. Un démarrage manuel ou une alerte répétée sur un conteneur déjà actif ne le modifie pas. Il repart de zéro quand le processus de l'API redémarre.

Pour observer une remédiation, lancer `python surveillant.py` dans un second terminal avec l'environnement virtuel actif. Arrêter un conteneur géré du TP, attendre le prochain contrôle (toutes les cinq secondes), puis relire les métriques. Arrêter le surveillant avec Ctrl+C avant les tests.

Si Docker a redémarré le conteneur et que la mise à jour NetBox échoue, l'API renvoie 502. Le compteur a tout de même augmenté. Vérifier les deux services avant de relancer l'opération.

## Vérification

Les tests Python simulent Docker et NetBox. Ils fonctionnent sans lancer les conteneurs du TP.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Pour les 50 vérifications du cours, utiliser l'API dans son conteneur. Si Uvicorn tourne dans le terminal, l'arrêter avec Ctrl+C puis relancer `docker compose up -d --build api`.

**Utiliser un environnement de TP dédié.** Le vérificateur nettoie les conteneurs dont le nom contient `verif-` et les machines virtuelles NetBox dont le nom commence par `verif-`.

```bash
python verifier.py
```

Pour isoler le TP8, exécuter `python verifier.py metriques`. Le bloc vérifie les valeurs Prometheus, les résumés des routes et les codes d'erreur documentés.

Le script `python inventaire.py` écrit dans `inventaire.json` l'état et les ressources des conteneurs ainsi que les informations NetBox. Ce fichier et `.env` restent locaux. Pour arrêter le laboratoire en conservant les données NetBox, exécuter `docker compose down`.

## Références

[Sujet](sujet.html) · [Contrat OpenAPI](contrat-openapi.yaml) · [Relevés du TP1](tp1-exploration.md) · [Tests GitHub Actions](.github/workflows/tests.yml) · [Bases de Python](https://docs.python.org/fr/3.12/tutorial/)
