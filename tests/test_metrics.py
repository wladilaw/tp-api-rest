import pytest

from verifier import lire_metriques


def metrics(client):
    response = client.get("/metrics")
    assert response.status_code == 200
    values, _ = lire_metriques(response.text)
    return values


def test_gauge_tracks_docker_changes_and_ignores_unmanaged_containers(client, backend):
    web = backend.container("web1")
    backend.container("cache1", state="exited")
    backend.container("externe", managed=False)
    before = metrics(client)
    assert before['adminapi_containers{state="running"}'] == 1
    assert before['adminapi_containers{state="exited"}'] == 1

    # Arrêt directement dans Docker, sans appel à notre API.
    backend.containers[web]["State"]["Status"] = "exited"
    after = metrics(client)
    assert after['adminapi_containers{state="running"}'] == 0
    assert after['adminapi_containers{state="exited"}'] == 2


def test_manual_start_is_not_a_remediation(client, backend, admin_headers):
    web = backend.container("web1", state="exited")
    response = client.post(f"/containers/{web}/start", headers=admin_headers)
    assert response.status_code == 200
    assert metrics(client)["adminapi_remediations_total"] == 0


@pytest.mark.parametrize("unavailable, expected", [("docker", 0), ("netbox", 1)])
def test_counter_tracks_actual_restarts_even_on_error(client, backend, unavailable, expected):
    backend.container("web1", state="exited")
    backend.failure = unavailable
    response = client.post("/webhooks/alerts", headers={"X-Webhook-Secret": "test-hook"},
                           json={"alert": "container_down", "container": "web1"})
    assert response.status_code == 502

    # Si seule la synchronisation NetBox échoue, Docker a déjà redémarré le conteneur.
    backend.failure = None
    values = metrics(client)
    assert values['adminapi_containers{state="running"}'] == expected
    assert values["adminapi_remediations_total"] == expected


def test_openapi_documents_public_text_metrics(client):
    spec = client.get("/openapi.json").json()
    operation = spec["paths"]["/metrics"]["get"]
    assert not operation.get("security", spec.get("security"))
    assert "text/plain" in operation["responses"]["200"]["content"]
    assert "502" in operation["responses"]
