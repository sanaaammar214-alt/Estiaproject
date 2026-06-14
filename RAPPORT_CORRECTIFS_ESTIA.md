# Rapport de correctifs — Projet ESTIA

**Projet :** ESTIA — Assistant conversationnel intelligent (RAG) pour Station A
**Date :** 13 juin 2026
**Objet :** Application et vérification des 5 correctifs issus de l'audit technique externe

---

## 1. Contexte

Un audit technique externe a identifié cinq problèmes réels dans le projet ESTIA
(assistant conversationnel RAG : backend FastAPI + frontend React, avec un moteur
de recommandation déterministe et un rapport LaTeX de PFE). Ce document récapitule,
pour chaque correctif : le problème initial, la modification appliquée, le fichier
concerné, et la preuve de vérification obtenue **par exécution réelle** (et non par
supposition). La dernière section liste honnêtement les limites restantes.

---

## 2. Correctifs appliqués

### Correctif 1 — Police Times manquante dans le LaTeX *(conformité au modèle)*

- **Fichier :** `rapport_latex/main.tex`
- **Problème :** le préambule chargeait uniquement `\usepackage{lmodern}`
  (Latin Modern), alors que le modèle de rapport impose Times New Roman 12.
- **Changement :** ajout de `\usepackage{mathptmx}` (police Times pour le texte
  ET les mathématiques), chargé **après** `lmodern` pour que Times l'emporte, en
  cohérence avec le `\usepackage[T1]{fontenc}` déjà présent.
- **Statut :** ✅ corrigé (modification appliquée) / ⚠️ compilation non vérifiée
  localement — aucun moteur LaTeX (pdflatex/xelatex) n'est installé sur la machine
  d'audit. Voir la section « Limites restantes ».

```latex
\usepackage[english,french]{babel}
\usepackage{lmodern}
% Police Times New Roman (texte ET maths) pour se conformer au modèle...
\usepackage{mathptmx}
```

---

### Correctif 2 — Le programme « INDH » n'était jamais recommandé *(bug logique)*

- **Fichier :** `rag/recommendation.py` (+ test dans `tests/test_recommendation.py`)
- **Problème :** le token `INDH` existait dans `PROGRAMME_LABELS`, dans `api/main.py`
  et dans `crm.py`, mais `infer_programme()` ne contenait aucun `return "INDH"`.
  Une phrase comme « projet local INDH » renvoyait `None`.
- **Changement :** ajout d'une règle INDH **générique**, placée **après** la règle
  `Fundpreneur_INDH` (règle 6) et la règle `INDH_Khemisset` (règle 1) pour ne pas
  leur voler la priorité : si `"indh"` apparaît dans le texte sans déclencheur
  spécifique, retourner `"INDH"`. Ajout du test `test_indh_generique`.
- **Statut :** ✅ corrigé et vérifié.

```python
# 6 bis. INDH générique : mention de l'INDH sans déclencheur spécifique
if "indh" in t:
    return "INDH"
```

**Preuve :**

```
$ python -c "from rag.recommendation import infer_programme; \
  print(infer_programme('projet local rattaché à l INDH'))"
INDH

# Non-régression des règles prioritaires :
Khemisset reste:   INDH_Khemisset
Fundpreneur reste: Fundpreneur_INDH
```

---

### Correctif 3 — Port backend incohérent *(bloque l'installation)*

- **Problème :** le port du backend différait selon les fichiers — 8080 dans
  `frontend/src/utils/api.js` et `start.bat`, 8002 dans `README.md` et
  `frontend/.env.example`, 8000 dans l'annexe E du rapport.
- **Changement :** harmonisation de **tout** sur le port **8000** (celui du rapport).
- **Fichiers modifiés :**
  - `frontend/src/utils/api.js` — défaut `http://localhost:8000`
  - `start.bat` — commande uvicorn + messages d'écho (port 8000)
  - `README.md` — commande de démarrage backend (8000)
  - `frontend/.env.example` — `VITE_API_URL=http://localhost:8000`
  - `rapport_latex/preliminaires/annexes.tex` — déjà sur 8000, aucune modification nécessaire
- **Statut :** ✅ corrigé et vérifié.

**Preuve :**

```
$ grep -rn "8080\|8002"   (hors node_modules)
No matches found
```

---

### Correctif 4 — `/chat` exposait `str(e)` au client *(sécurité)*

- **Fichier :** `api/main.py`
- **Problème :** `raise HTTPException(500, str(e))` renvoyait le message brut de
  l'exception au client.
- **Changement :** la trace complète est désormais journalisée côté serveur via
  `logger.exception(...)`, et le client ne reçoit qu'un message générique :
  « Erreur interne, réessayez plus tard ».
- **Statut :** ✅ corrigé.

```python
except Exception:
    logger.exception("Erreur pipeline RAG dans /chat")
    raise HTTPException(500, "Erreur interne, réessayez plus tard")
```

---

### Correctif 5 — Robustesse phase 2 + faux positifs darija *(qualité)*

- **Fichier :** `rag/chain.py`
  - **Problème :** le message factice de recommandation n'était injecté que si
    `user_turn == 5` exactement.
  - **Changement :** injection pour `user_turn >= 5` (tant qu'un `rec_token`
    existe), afin que la recommandation reste cohérente après le tour 5.
- **Fichier :** `api/main.py`
  - **Problème :** `"kain"` et `"labas"` dans `_DARIJA_LATIN_MARKERS` provoquaient
    des faux positifs sur des phrases françaises (« kain un probleme » → darija).
  - **Changement :** retrait de `"kain"` (on garde `"kayn"`, moins ambigu) et de
    `"labas"`, justifié en commentaire comme cela avait déjà été fait pour `"fin"`.
- **Statut :** ✅ corrigé et vérifié.

**Preuve :**

```
$ python -c "from api.main import detect_language as d; ..."
kain un probleme -> fr
labas            -> fr
kayn chi mochkil -> darija
```

---

## 3. Résultats de la Phase 2 (vérification)

| Vérification | Commande | Résultat |
|---|---|---|
| Compilation Python | `python -m py_compile rag/recommendation.py api/main.py rag/chain.py tests/test_recommendation.py` | `PY_COMPILE_OK` |
| Tests unitaires | `python -m unittest tests.test_recommendation -v` | **27 tests — OK** (26 existants + 1 nouveau) |
| Inférence INDH | `infer_programme('projet local rattaché à l INDH')` | `INDH` |
| Cohérence des ports | `grep -rn "8080\|8002"` | aucune occurrence |
| 14 programmes cohérents | comparaison `recommendation.py` / `crm.py` / `api/main.py` | identiques (14 = 14 = 14) |
| Faux positifs darija | `detect_language("kain un probleme")` | `fr` (corrigé) |

**Détail des tests unitaires :**

```
Ran 27 tests in 0.008s

OK
```

**Cohérence des 14 programmes :**

```
recommendation.py: 14
crm.py:            14
api/main.py:       14
identiques: True
diff: set()
```

---

## 4. Limites restantes / pistes

- **Compilation LaTeX non vérifiée localement (Correctif 1).** Aucun moteur LaTeX
  (`pdflatex`, `xelatex`) ni `pandoc` n'est installé sur la machine d'audit. L'ajout
  de `\usepackage{mathptmx}` est une instruction standard et sans risque connu de
  conflit avec les paquets déjà chargés, mais la compilation effective du rapport
  doit être confirmée sur Overleaf ou une installation TeX complète. Note : charger
  `lmodern` **et** `mathptmx` est redondant ; on pourrait à terme retirer `lmodern`,
  mais l'ordre actuel (Times chargé en dernier) suffit pour la conformité demandée.
- **Artefact `rapport_latex/main.pdf` périmé (Correctif 3).** Toutes les sources
  `.tex` sont sur le port 8000, mais le PDF déjà compilé `rapport_latex/main.pdf`
  (artefact de build) contient encore une ancienne valeur. Il ne peut pas être
  régénéré localement faute de moteur LaTeX : il faut le recompiler sur Overleaf
  pour qu'il reflète les sources corrigées.
- **`/chat` — fuite d'information résiduelle ailleurs.** Le Correctif 4 ne couvre
  que l'endpoint `/chat`. D'autres endpoints renvoient encore des détails
  d'exception : `/profile` (`HTTPException(500, f"Erreur analyse: {e}")`) et
  `/crm/stage-changed` (`{"status": "error", "detail": str(e)}`). Hors périmètre de
  l'audit, mais à durcir de la même façon si la sécurité est prioritaire.
- **Détection darija heuristique.** Le retrait de `"kain"`/`"labas"` réduit les faux
  positifs sur des phrases françaises, mais la détection reste basée sur un
  dictionnaire de marqueurs : d'autres collisions latines restent possibles. Une
  détection statistique (n-grammes) serait plus robuste à terme.
- **Tests d'intégration absents.** Les 27 tests couvrent `infer_programme`. Les
  correctifs sur `chain.py` (injection ≥ tour 5) et sur `/chat` ne sont pas couverts
  par des tests automatisés ; ils ont été vérifiés manuellement / par compilation.

---

*Document généré dans le cadre de l'audit + correctifs ESTIA — 13 juin 2026.*
