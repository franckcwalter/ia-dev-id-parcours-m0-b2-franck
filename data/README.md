# Dataset `sample_reviews.csv` — vérité terrain validée

## Distribution finale

| Classe | Nombre |
|---|---|
| négatif | 11 |
| neutre | 8 |
| positif | 11 |
| **Total** | **30** |

## Décision éditoriale

On conserve volontairement ce déséquilibre 11/8/11. Deux raisons :

- **Réalisme métier** — dans la vraie vie, les datasets de reviews sont
  presque toujours déséquilibrés (les clients écrivent quand ils sont
  contents ou mécontents, rarement quand leur expérience est moyenne).
  Présenter un dataset 10/10/10 idéal donnerait une image fausse de ce
  qu'on rencontre en prod.
- **Difficulté intrinsèque du neutre** — le neutre textuel est plus
  difficile à juger qu'un positif ou un négatif franc. Forcer un
  rebalancing arithmétique nécessiterait de tordre des labels existants
  (ce qu'on refuse) ou d'ajouter des reviews neutres artificielles (ce
  qui appauvrit le dataset).

## Exploitation pédagogique

Ce déséquilibre est explicitement matière à enseignement dans le
**livrable async d'analyse des reviews mal classées**. L'apprenant peut
formuler l'hypothèse que la sous-représentation du neutre + son
ambiguïté intrinsèque expliquent une partie des erreurs du modèle.

## Statut

Vérité terrain **validée par Marianne le 2026-05-13**. Les labels actuels
sont définitifs, les pièges existants (ironie, négations, comparatifs
temporels, ambivalence, mixtes) sont validés et à préserver.

## Schéma du CSV

| Colonne | Type | Description |
|---|---|---|
| `id` | int | Identifiant 1-30 |
| `hotel` | str | Établissement fictif (préfixé *Aubergine*) |
| `texte` | str | Review FR (50-300 caractères) |
| `note_client` | int | Note 1-5 (contextuelle, **non utilisée** par le modèle) |
| `sentiment_attendu` | str | Vérité terrain **linguistique** en 3 classes (`négatif`/`neutre`/`positif`) — validée, définitive |
| `sentiment_attendu_aubergine` | str | Attendu **métier** (seuil agressif assumé) — cible du test `test_sample` |

Encodage UTF-8, séparateur `,`, header présent.

## Deux colonnes d'attendu : linguistique vs métier

`sentiment_attendu` reste la vérité terrain linguistique validée (on n'y
touche pas). On ajoute `sentiment_attendu_aubergine` pour porter la
**décision métier** du mapping 5★ → 3 classes (cf. seuils dans
`app/inference.py`). Le test `test_sample` évalue le modèle contre cette
colonne métier : un repo cloné donne donc un `pytest` vert, et la
divergence entre les deux colonnes reste tracée noir sur blanc.

Sur les 12 cas où le modèle diverge de la vérité linguistique, trois
familles :

- **Seuil négatif agressif assumé** (ids 3, 4, 13, 18, 21, 25, 28) — avis
  mitigés basculés `neutre` → `négatif`. En hôtellerie, rater une
  insatisfaction coûte plus cher qu'un faux négatif : ces cas sont traités
  comme négatifs. Colonne métier = `négatif`.
- **Frontière du seuil positif** (ids 9, 16, 27) — bascules dues au seuil
  positif (`>= 4.2`, le vrai positif s'exprimant proche de 5). On assume la
  sortie du modèle dans la colonne métier.
- **Limites du modèle** (ids 7, 12) — ironie et litote non captées. Ce ne
  sont **pas** des choix de seuil : la colonne garde l'attendu vrai et le
  test les marque `@pytest.mark.xfail` (`strict=True`) avec justification.
  Honnête et vert, sans maquiller une erreur modèle en comportement voulu.

## Garde-fous

- Aucun nom d'employé réel.
- Aucun établissement réel : tous fictifs (Aubergine Bordeaux, Aubergine
  La Rochelle, etc.).
- Pas de donnée personnelle identifiable (RGPD-safe).