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

## Justification du seuil de mapping

Plutôt qu'un simple argmax, on calcule la note moyenne attendue (somme de chaque étoile pondérée par sa probabilité) pour refléter toute l'hésitation du modèle.

En hôtellerie, le risque majeur est de rater une insatisfaction : nous haussons donc le seuil 'négatif' jusqu'à < 3.5 afin de capturer et traiter tous les avis mitigés ou suspects. À l'inverse, la vraie satisfaction client s'exprimant souvent de manière extrême (proche de 5), le seuil 'positif' est fixé à >= 4.2.

```python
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
```

## Analyse de reviews mal classées

| Avis | Attendu | Obtenu | Hypothèse |
|------|---------|--------|-----------|
| « On a passé un séjour qu'on n'oubliera pas. La climatisation en panne en plein août, sympa. » | négatif | positif | **Ironie** : le modèle prend le ton positif au premier degré (« n'oubliera pas », « sympa ») sans saisir le sarcasme. |
| « Pas mauvais du tout, on s'attendait à pire vu les avis. Bonne surprise sur le rapport qualité-prix. » | positif | négatif | Notre **choix de mapping** (seuil négatif haut, < 3.5) génère des **faux négatifs** sur les avis mitigés mais globalement satisfaits. |
| « Petit déjeuner buffet correct mais sans surprise. Chambre propre, literie ferme. Standard. » | neutre | négatif | Même cause : un avis clairement **standard** bascule en négatif à cause du seuil 3.5. |
| « Pas mal du tout pour le prix. Petit-déjeuner basique mais correct. Bonne adresse pour un weekend court. » | positif | neutre | **Seuil positif haut** (>= 4.2) : un avis satisfait mais modéré reste sous la barre et tombe en neutre. |
| « Hôtel propre, bien tenu, mais sans personnalité. Aucun défaut, aucune émotion non plus. » | neutre | négatif | **Seuil négatif haut** (< 3.5) : un avis sans relief a de fortes chances de basculer en négatif. |

| Classe attendue | Échecs | Réussite |
|------|------|------|
| négatif | 1/11 (ironie) | 10/11 |
| positif | 3/11 | 8/11 |
| neutre | 8/8 | 0/8 |

Conclusion : Il semble que c'est notre parti pris de mettre des seuils élevés qui donne les résultats. On attrape bien les négatifs, mais presque tous les neutres basculent en négatif, et quelques positifs limites passent en neutre. Le seul vrai raté du modèle lui-même, c'est l'avis ironique qu'il a pris au premier degré.

## Pourquoi un modèle NLP plutôt qu'un LLM ?

- modèle adapté à la tâche : modèle spécialisé dans la tâche de classement, plutôt qu'utiliser un modèle généraliste, modèle plus déterministe et moins d'hallucinations 
- latence : la réponse est quasi instantannée avec le NLP, une fois qu'il est chargé en mémoire
- taille du modèle : le modèle est plus léger, donc rapide et consomme peu, peut tourner en local sur un CPU, et coût d'inférence très limité 
- transparence : on connait le dataset sur lequel le modèle a été entraîné, puis on a la main sur le mapping vers la réponse finale, et donc on peut l'ajuster en fonction du besoin client, à partir des scores fournis par le modèle
- confidentialité / RGPD : modèle local, donc les avis clients ne sont pas partagés avec des tiers 
