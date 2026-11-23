# TP1 : exploration des API

Les commandes sont prévues pour Git Bash. Les codes HTTP ont été relevés avec cURL sur le laboratoire Docker et NetBox.

## Docker

```bash
docker run -d --name web1 --label adminapi.managed=true nginx:alpine
docker run -d --name intrus nginx:alpine

D=http://127.0.0.1:2375
curl -i "$D/version"
curl -i "$D/containers/json?all=true"
curl -i --get "$D/containers/json" --data-urlencode 'all=true' \
  --data-urlencode 'filters={"label":["adminapi.managed=true"]}'
curl -i "$D/containers/web1/json"
curl -i -X POST "$D/containers/web1/stop?t=1"
curl -i -X POST "$D/containers/web1/stop?t=1"
curl -i "$D/containers/conteneur-inconnu/json"
```

| Appel | Code constaté | Observation |
|---|---|---|
| Version Docker | 200 | L'API Engine répond. |
| Tous les conteneurs | 200 | `web1` et `intrus` figurent dans la liste. |
| Conteneurs avec label | 200 | `web1` est présent et `intrus` est absent. |
| Détail de `web1` | 200 | L'identifiant correspond au conteneur créé. |
| Premier arrêt | 204 | `web1` s'arrête. |
| Second arrêt | 304 | `web1` est déjà arrêté. |
| Conteneur inconnu | 404 | Docker ne trouve pas le conteneur. |

## NetBox

Ouvrir l'interface NetBox sur `http://127.0.0.1:8080` et vérifier que Swagger répond. Demander ensuite un token à l'API avec le compte du laboratoire.

```bash
N=http://127.0.0.1:8080/api
curl -i "$N/schema/swagger-ui/"
curl -i "$N/users/tokens/provision/" \
  -H 'Accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin"}'
```

Assembler `nbt_<key>.<token>` à partir de `key` et `token` dans la réponse. Garder la valeur complète uniquement dans `NETBOX_TOKEN` dans `.env`.

Avec les variables chargées dans Git Bash :

```bash
set -a
source .env
set +a
N="$NETBOX_URL/api"

curl -i "$N/status/" -H "Authorization: Bearer $NETBOX_TOKEN"
curl -i "$N/virtualization/cluster-types/" \
  -H "Authorization: Bearer $NETBOX_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name":"Docker","slug":"docker"}'
```

Relever l'identifiant du type Docker renvoyé, puis le saisir dans une variable :

```bash
read -p "Identifiant du type Docker : " TYPE_ID
curl -i "$N/virtualization/clusters/" \
  -H "Authorization: Bearer $NETBOX_TOKEN" \
  -H 'Content-Type: application/json' \
  -d "{\"name\":\"docker-local\",\"type\":$TYPE_ID}"
curl -i --get "$N/virtualization/clusters/" \
  -H "Authorization: Bearer $NETBOX_TOKEN" \
  --data-urlencode 'name=docker-local'
```

| Appel | Code constaté |
|---|---|
| Ouverture de Swagger | 200 |
| Provisionnement du token | 201 |
| Statut NetBox | 200 |
| Création du type `Docker` | 201 |
| Création du cluster `docker-local` | 201 |
| Lecture du cluster `docker-local` | 200 |

La dernière requête a confirmé la présence de `docker-local` dans NetBox 4.7.5. Si le type ou le cluster existe déjà lors d'un nouvel essai, le relire par un `GET`.

Dépôt : https://github.com/wladilaw/tp-api-rest
