# tests/test_predict.py
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_predict_cas_valide(client):
    r = client.post("/predict", json={"texte": "Personnel charmant, chambre impeccable !"})
    assert r.status_code == 200
    body = r.json()
    assert set(body.keys()) == {"sentiment", "scores_5_stars", "model_name", "latence_ms"}
    assert body["sentiment"] in {"négatif", "neutre", "positif"}
    assert set(body["scores_5_stars"].keys()) == {"1 star", "2 stars", "3 stars", "4 stars", "5 stars"}
    assert body["latence_ms"] >= 0


@pytest.mark.parametrize("texte", ["", "a" * 2001])
def test_predict_texte_invalide(client, texte):
    r = client.post("/predict", json={"texte": texte})
    assert r.status_code == 422


@pytest.mark.parametrize(
    "texte,attendu",
    [
        (
            "Séjour catastrophique. Chambre sale et puante, personnel insultant, "
            "nuit blanche à cause du bruit. Une honte, à fuir absolument.",
            "négatif",
        ),
        (
            "Séjour parfait du début à la fin ! Personnel adorable, chambre "
            "luxueuse et impeccable, petit-déjeuner exceptionnel. On reviendra !",
            "positif",
        ),
        (
            "Bon séjour dans l'ensemble, hôtel agréable et bien situé. "
            "Quelques petits détails à améliorer mais rien de grave.",
            "neutre",
        ),
    ],
)
def test_predict_classe_attendue(client, texte, attendu):
    r = client.post("/predict", json={"texte": texte})
    assert r.status_code == 200
    assert r.json()["sentiment"] == attendu