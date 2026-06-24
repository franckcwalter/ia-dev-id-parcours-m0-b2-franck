"""UI Streamlit pour le service NLP Aubergine Hôtels.

Au clone, l'UI s'affiche mais ne consomme PAS encore l'API. À toi de :

1. Implémenter l'appel à `POST /predict` via httpx (Tâche 4 du brief).
2. Gérer les erreurs (API down, timeout 10 s).
3. Afficher le sentiment avec une couleur selon la classe :
   - 🔴 négatif → couleur rouge
   - 🟠 neutre  → couleur orange
   - 🟢 positif → couleur verte
4. Afficher les probabilités 5 étoiles brutes en barres (st.bar_chart).

L'URL de l'API est dans la variable d'environnement `API_URL`
(injectée par docker-compose, vaut `http://api-nlp:8000`).
"""
from __future__ import annotations

import os

import httpx
import streamlit as st


API_URL: str = os.getenv("API_URL", "http://api-nlp:8000")


st.set_page_config(
    page_title="Aubergine Hôtels — sentiment FR",
    page_icon="🍆",
    layout="centered",
)

st.title("🍆 Aubergine Hôtels — qualification du sentiment")
st.caption(
    "Démo interne : copie une review FR, le service NLP renvoie son sentiment "
    "en 3 classes (négatif / neutre / positif)."
)

texte = st.text_area(
    "Texte de la review",
    height=150,
    placeholder="Ex : Personnel charmant, chambre impeccable, on reviendra !",
)

if st.button("Analyser", type="primary", disabled=not texte.strip()):
    try:
        with st.spinner("Analyse du sentiment en cours…"):
            response = httpx.post(
                f"{API_URL}/predict",
                json={"texte": texte},
                timeout=10,
            )
        response.raise_for_status()
        data = response.json()
    except httpx.TimeoutException:
        st.error("Le service met trop de temps à répondre (>10 s). Relance l'analyse.")
    except httpx.HTTPStatusError as exc:
        st.error(f"Le service a renvoyé une erreur {exc.response.status_code} : {exc.response.text}")
    except httpx.HTTPError as exc:
        st.error(f"Impossible de contacter le service NLP : {exc}")
    else:
        sentiment = data["sentiment"]
        encadre = {"négatif": st.error, "neutre": st.warning, "positif": st.success}
        encadre[sentiment](f"Sentiment : **{sentiment}**")

        st.bar_chart(data["scores_5_stars"])

with st.sidebar:
    st.markdown(f"**API URL** : `{API_URL}`")
    st.markdown(
        "**Statut** : à brancher (Tâche 4).\n\n"
        "Une fois branchée, l'UI doit afficher :\n"
        "- Le sentiment (3 classes)\n"
        "- Les probas 5★ brutes\n"
        "- Un message d'erreur clair si l'API tombe"
    )