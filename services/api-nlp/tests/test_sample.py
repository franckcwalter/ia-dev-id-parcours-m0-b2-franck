import csv
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


def _charger_reviews() -> list[tuple[str, str]]:
    candidats = [Path("/app/data/sample_reviews.csv")]
    parents = Path(__file__).resolve().parents
    if len(parents) >= 4:
        candidats.append(parents[3] / "data" / "sample_reviews.csv")

    for candidat in candidats:
        if candidat.exists():
            with candidat.open(encoding="utf-8") as f:
                return [(row["texte"], row["sentiment_attendu"]) for row in csv.DictReader(f)]
    return []


REVIEWS = _charger_reviews()

_resultats: list[tuple[str, str, str]] = []


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module", autouse=True)
def _rapport():
    yield
    if not _resultats:
        return
    reussis = sum(attendu == obtenu for _, attendu, obtenu in _resultats)
    print(f"\n{'résultat':<10}{'attendu':<10}{'obtenu':<10}review")
    for texte, attendu, obtenu in _resultats:
        marque = "✓" if attendu == obtenu else "✗ ÉCART"
        print(f"{marque:<10}{attendu:<10}{obtenu:<10}{texte[:60]}")
    print(f"\nExactitude : {reussis}/{len(_resultats)} ({reussis / len(_resultats):.0%})")


@pytest.mark.skipif(not REVIEWS, reason="sample_reviews.csv introuvable (monter ./data dans le conteneur)")
@pytest.mark.parametrize(
    "texte,attendu",
    REVIEWS,
    ids=[texte[:50] for texte, _ in REVIEWS],
)
def test_predict_sample(client, texte, attendu):
    obtenu = client.post("/predict", json={"texte": texte}).json()["sentiment"]
    _resultats.append((texte, attendu, obtenu))
    assert obtenu == attendu, f"attendu={attendu!r} · obtenu={obtenu!r} · « {texte} »"