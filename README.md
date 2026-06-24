# M0-B2 — Sentiment FR chez Aubergine Hôtels

Service de **classification de sentiment** sur des avis clients en français.
La stack tourne avec `docker compose` et expose deux services : une interface
Streamlit et une API FastAPI servant un modèle DistilCamemBERT.

> 📄 Le brief complet du projet est disponible dans [`BRIEF.md`](./BRIEF.md).

## 🚀 Démarrage

```bash
docker compose up --build
```

- Interface utilisateur : http://localhost:8501
- API : http://localhost:8000 (routes `/health`, `/info`, `/predict`)

## 🏗️ Architecture

```mermaid
flowchart TB
 subgraph net["Réseau privé Docker « m0b2-net »"]
        UI@{ label: "🎨 Interface utilisateur (service « ui-streamlit »)<br>Application Streamlit, accessible sur le port 8501<br>Champ de saisie de l'avis + bouton « Analyser »<br>Contacte l'API à l'adresse interne http://api-nlp:8000" }
        API@{ label: "⚙️ Interface de programmation (service « api-nlp »)<br>Application FastAPI, accessible sur le port 8000<br>Route /health : le service est-il en vie ?<br>Route /info : informations sur le modèle<br>Route /predict : analyse le sentiment d'un avis" }
        PIPE@{ label: "🧠 Modèle d'intelligence artificielle<br>cmarkea/distilcamembert-base-sentiment<br>Version allégée de CamemBERT, spécialisée français<br>Chargé une seule fois au démarrage de l'API<br>Donne une note brute de 1 à 5 étoiles" }
  end
 subgraph vols["Dossiers du disque partagés avec les conteneurs (volumes)"]
        MODELS[("📦 Dossier ./models<br>Stocke le modèle téléchargé depuis HuggingFace<br>Évite de le retélécharger à chaque démarrage")]
        LOGS@{ label: "📝 Dossier ./logs<br>Conserve les journaux d'activité de l'API<br>écrits par la bibliothèque Loguru" }
        DATA[("📄 Dossier ./data<br/>Jeu d'avis d'exemple (sample_reviews.csv)<br/>Monté en lecture seule<br/>Utilisé par les tests pour valider /predict")]
  end
 subgraph host["🖥️ Machine hôte exécutant Docker"]
        net
        vols
  end
    User@{ label: "👤 Équipe qualité d'Aubergine Hôtels<br>saisit un avis client à analyser" } -- "1 . Ouvre l'interface dans son navigateur (port 8501)" --> UI
    UI -- "2 . Envoie l'avis : requête POST vers /predict" --> API
    API -- "3 . Transmet le texte au modèle" --> PIPE
    PIPE -- "4 . Renvoie les probabilités de 1 à 5 étoiles,<br>converties en 3 classes : négatif / neutre / positif" --> API
    API -- "5 . Réponse au format JSON avec le sentiment final" --> UI
    PIPE -. lit / écrit le modèle .-> MODELS
    API -. écrit ses journaux .-> LOGS
    API -. peut lire les exemples .-> DATA

    UI@{ shape: rect}
    API@{ shape: rect}
    PIPE@{ shape: rect}
    LOGS@{ shape: cylinder}
    DATA@{ shape: cylinder}
    User@{ shape: stadium}
     UI:::svc
     API:::svc
     PIPE:::svc
     MODELS:::vol
     LOGS:::vol
     DATA:::vol
    classDef svc fill:#1f6feb,stroke:#0b3a8c,color:#fff
    classDef vol fill:#2d333b,stroke:#555,color:#ddd
```