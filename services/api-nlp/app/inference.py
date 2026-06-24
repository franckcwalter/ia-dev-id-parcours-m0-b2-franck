"""Logique d'inférence pour la classification de sentiment.

Le modèle CamemBERT chargé sort des labels 5 étoiles
(`'1 star'`, `'2 stars'`, ..., `'5 stars'`). Le métier (Aubergine Hôtels)
veut 3 classes (`négatif`, `neutre`, `positif`).

→ Ton travail dans ce fichier :
   1. Implémenter `predict_sentiment()` (récupère scores 5★ + appelle map).
   2. Implémenter `map_stars_to_sentiment()` (mapping 5★ → 3 classes).
   3. Justifier le seuil retenu en commentaire (cf. brief).

Le pipeline transformers est chargé une seule fois au démarrage, dans
`main.py` (lifespan), et stocké dans `state["pipeline"]`. Tu le récupères
en argument.
"""

from __future__ import annotations

import time
from typing import Any

from fastapi import HTTPException, status
from loguru import logger

from app.schemas import Sentiment, SentimentOut


def map_stars_to_sentiment(scores_dict: dict[str, float]) -> Sentiment:
    """
    Mappe un label (5 étoiles) vers un Sentiment (négatif, neutre, positif)


    Args:
        star_label: label produit par le modèle (ex: '4 stars').

    Returns:
        Sentiment 3 classes.

    Raises:
        ValueError: si `star_label` n'est pas dans le format attendu.
    """

    # JUSTIFICATION DU MAPPING (Moyenne pondérée & Seuils Métier) :
    # Plutôt qu'un simple argmax, on calcule la note moyenne attendue (somme de chaque étoile pondérée par sa probabilité)
    # pour refléter toute l'hésitation du modèle.
    # En hôtellerie, le risque majeur est de rater une insatisfaction : nous haussons donc le seuil 'négatif' jusqu'à < 3.5
    # afin de capturer et traiter tous les avis mitigés ou suspects. À l'inverse, la vraie satisfaction client s'exprimant
    # souvent de manière extrême (proche de 5), le seuil 'positif' est fixé à >= 4.2.

    mean_score = (
        (1.0 * scores_dict.get("1 star", 0.0))
        + (2.0 * scores_dict.get("2 stars", 0.0))
        + (3.0 * scores_dict.get("3 stars", 0.0))
        + (4.0 * scores_dict.get("4 stars", 0.0))
        + (5.0 * scores_dict.get("5 stars", 0.0))
    )

    if mean_score < 3.5:
        return "négatif"
    elif mean_score < 4.2:
        return "neutre"
    else:
        return "positif"


def predict_sentiment(pipeline: Any, text: str, model_name: str) -> SentimentOut:
    """Inférence de sentiment sur un texte FR.

    Args:
        pipeline: pipeline `transformers.pipeline("text-classification", ...)`
            chargé au démarrage de l'API.
        text: texte FR de la review.
        model_name: identifiant HF du modèle (passé pour traçabilité).

    Returns:
        SentimentOut avec sentiment 3 classes, scores 5★ bruts, et latence ms.
    """
    start = time.perf_counter()

    truncated = (text[:80] + "...") if len(text) > 80 else text
    try:
        result = pipeline(text)
    except Exception:
        logger.exception(f"Erreur pipeline — Input: {truncated}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur d'inférence du modèle",
        )

    result_dict = {item["label"]: item["score"] for item in result[0]}

    sentiment = map_stars_to_sentiment(result_dict)

    inference_time = (time.perf_counter() - start) * 1000
    logger.info(
        f"Input: {truncated} | Prediction: {sentiment} | Latency: {inference_time:.1f}ms"
    )
    return SentimentOut(
        sentiment=sentiment,
        latence_ms=inference_time,
        model_name=model_name,
        scores_5_stars=result_dict,
    )
