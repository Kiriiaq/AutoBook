# Rapport de qualification — AutoBook v2.2.0

> **Template à remplir après exécution de la campagne.**
> Toutes les sections marquées `[à compléter]` doivent être remplies par le testeur.

---

## 1. Identification

| Champ | Valeur |
|---|---|
| Outil | AutoBook |
| Version testée | 2.2.0 |
| Testeur | `[à compléter]` |
| Date début campagne | `[YYYY-MM-DD]` |
| Date fin campagne | `[YYYY-MM-DD]` |
| Environnement matériel | `[ex : Dell Latitude i7-1265U, 16 Go RAM, SSD NVMe]` |
| OS | Windows 11 Home 10.0.26200 |
| Python | 3.11.9 (64 bits) |
| CustomTkinter | 5.2.2 |
| Build | `[Mode script | AutoBook.exe production | AutoBook_DEBUG.exe]` |
| Hash commit | `[git rev-parse HEAD]` |

---

## 2. Périmètre testé

### 2.1 Fonctionnalités couvertes
- IHM principale (90 éléments) — cf. [`validation_ihm.html`](validation_ihm.html)
- Génération PDF unitaire et en lot
- Multi-projets avec bibliothèque persistante
- Raccourcis clavier (Ctrl+1..5, Ctrl+G/N/S, Echap)
- Annulation coopérative (Lot D)
- Cache d'images
- Templates et thèmes
- Multi-langues (Latin, CJK, Thai, Arabe)
- Build EXE (production + debug)

### 2.2 Fonctionnalités exclues du périmètre
- Performance sur > 1000 photos (T-053 est à 200 étapes × 5 photos)
- Comportement réseau (font_manager téléchargement) — fonts pré-installées
- Compatibilité macOS / Linux (Windows uniquement)
- Modules tests internes (`tests/test_modules.py`)

### 2.3 Données de test
- 15 dossiers d'inputs réalistes dans `test/inputs/`
- 50 photos JPG pour cas nominal (couvre F-01 à F-09)
- 1000 photos pour cas volumineux (T-053)
- **Photos RAW et HEIC : PLACEHOLDERS octets aléatoires** (T-058, T-059) — voir note ci-dessous
- 4 trip.json invalides ou minimaux pour cas limites

> ⚠ **Note T-058/T-059 (Lot J)** : Les fichiers RAW (.nef/.cr2/.dng) et HEIC dans
> `test/inputs/input_photos_raw/` et `test/inputs/input_photos_heic/` sont des
> **placeholders d'octets aléatoires renommés**. `rawpy.imread()` et `pillow_heif`
> ne pourront PAS les décoder et lèveront une exception.
>
> Ces tests valident **uniquement la gestion d'erreur** d'AutoBook face à un format
> RAW/HEIC, pas le décodage réel. Pour une validation fonctionnelle complète :
> 1. Remplacer manuellement les fichiers placeholder par 1 vrai NEF + 1 vrai CR2 +
>    1 vrai DNG (~1 Mo chacun) dans `photos/`.
> 2. Remplacer les 3 .heic par de vraies photos iPhone HEIC.
> 3. Relancer `python test\scripts\run_tests.py input_photos_raw input_photos_heic`.
>
> En l'absence de vrais fichiers, déclarer T-058 et T-059 comme **N/A — placeholders**
> dans `matrice_tests.xlsx`.

---

## 3. Synthèse chiffrée

> Données extraites de `matrice_tests.xlsx` (feuille **Synthèse**).

### 3.1 Par catégorie

| Catégorie | Total | OK | NOK | N/A | Taux OK |
|---|---:|---:|---:|---:|---:|
| IHM | 30 | `[ ]` | `[ ]` | `[ ]` | `[ ]` % |
| Paramètres | 15 | `[ ]` | `[ ]` | `[ ]` | `[ ]` % |
| Entrées | 15 | `[ ]` | `[ ]` | `[ ]` | `[ ]` % |
| Sorties | 15 | `[ ]` | `[ ]` | `[ ]` | `[ ]` % |
| Cas limites | 10 | `[ ]` | `[ ]` | `[ ]` | `[ ]` % |
| Performance | 6 | `[ ]` | `[ ]` | `[ ]` | `[ ]` % |
| Robustesse | 9 | `[ ]` | `[ ]` | `[ ]` | `[ ]` % |
| Régression | 3 | `[ ]` | `[ ]` | `[ ]` | `[ ]` % |
| **TOTAL** | **103** | `[ ]` | `[ ]` | `[ ]` | `[ ]` % |

### 3.2 Par sévérité

| Sévérité | Total | OK | NOK | Taux OK |
|---|---:|---:|---:|---:|
| Bloquant | 12 | `[ ]` | `[ ]` | `[ ]` % |
| Majeur | 64 | `[ ]` | `[ ]` | `[ ]` % |
| Mineur | 26 | `[ ]` | `[ ]` | `[ ]` % |
| Cosmétique | 1 | `[ ]` | `[ ]` | `[ ]` % |

### 3.3 Taux global de réussite

**`[XX]` % de tests OK sur tests exécutés (hors N/A).**

---

## 4. Anomalies détectées

> À remplir après campagne. Une ligne par anomalie. Sévérité Bloquant/Majeur/Mineur/Cosmétique.

| ID Ano | ID Test | Sévérité | Description | Reproductibilité | Contournement | Statut |
|---|---|---|---|---|---|---|
| ANO-001 | T-XXX | `[ ]` | `[ ]` | `[ ]` | `[ ]` | `[ ]` |
| ANO-002 | | | | | | |

**Légende reproductibilité** : Systématique / Intermittente / Une seule occurrence.
**Légende statut** : Ouvert / En cours / Résolu / Fermé / Différé.

---

## 5. Couverture fonctionnelle (matrice exigences × tests)

| Exigence | Description | Tests associés | Couverture |
|---|---|---|---|
| REQ-001 | Sélection dossier source | T-003, T-046, T-060 | `[ ]` |
| REQ-002 | Sélection fichier sortie | T-004 | `[ ]` |
| REQ-003 | Génération PDF | T-031..T-040, T-046..T-060, T-061..T-072, T-084 | `[ ]` |
| REQ-004 | CRUD bibliothèque | T-021, T-022, T-025, T-026, T-030 | `[ ]` |
| REQ-005 | Génération en lot | T-023, T-081, T-091 | `[ ]` |
| REQ-006 | Aperçu temps réel | T-075, T-088 | `[ ]` |
| REQ-007 | Modes UI | T-001, T-002 | `[ ]` |
| REQ-008 | Raccourcis clavier | T-016..T-020, T-028, T-029, T-101 | `[ ]` |
| REQ-009 | Annulation traitement | T-080, T-093, T-094, T-095, T-096 | `[ ]` |
| REQ-010 | Protection double-clic | T-092 | `[ ]` |
| REQ-011 | Barre progression visible | T-079, T-102 | `[ ]` |
| REQ-012 | Validation d'entrée | T-047, T-048, T-049, T-050, T-083 | `[ ]` |
| REQ-013 | Persistance paramètres | T-073, T-074 | `[ ]` |
| REQ-014 | Templates | T-063 | `[ ]` |
| REQ-015 | Thèmes couleurs | T-064 | `[ ]` |
| REQ-016 | Typographie configurable | T-041 | `[ ]` |
| REQ-017 | Filigrane optionnel | T-042, T-065 | `[ ]` |
| REQ-018 | Style photos | T-043 | `[ ]` |
| REQ-019 | Multi-langues | T-054..T-057, T-071, T-072, T-085 | `[ ]` |
| REQ-020 | Wizard onboarding | T-100 | `[ ]` |
| REQ-021 | Cache images | T-082, T-090 | `[ ]` |
| REQ-022 | Confirmation suppression projet | T-027, T-103 | `[ ]` |
| REQ-023 | Confirmation vidage biblio | T-024 | `[ ]` |
| REQ-024 | Boutons P0 désactivés sans source | T-076, T-077, T-078 | `[ ]` |
| REQ-025 | Repères coupe / fond perdu | T-044, T-066 | `[ ]` |
| REQ-026 | Mode livre | T-067 | `[ ]` |
| REQ-027 | Mosaïque intelligente | T-068 | `[ ]` |
| REQ-028 | Photos pleine page | T-069 | `[ ]` |
| REQ-029 | Titres automatiques | T-045, T-070 | `[ ]` |
| REQ-030 | Build EXE prod + debug | T-087 | `[ ]` |

**Couverture totale** : 30 exigences / 30 → 100 % d'exigences avec au moins 1 test associé.

---

## 6. Conclusion

> À remplir après campagne. Choisir l'une des 3 options :

### ☐ GO — Validation sans réserve
Tous les tests Bloquants et Majeurs sont OK, les anomalies restantes sont Mineures ou Cosmétiques.

### ☐ GO conditionnel
Conditions à lever avant déploiement :
1. `[ANO-XXX résolu]`
2. `[Test T-XXX rejoué après correction]`
3. `[ ]`

### ☐ NO-GO — Validation refusée
Motifs :
1. `[Bloquant ANO-XXX]`
2. `[Taux de réussite Bloquant < 100 %]`
3. `[ ]`

---

## 7. Annexes

| Document | Lien |
|---|---|
| Matrice de tests | [`matrice_tests.xlsx`](matrice_tests.xlsx) |
| Checklist IHM interactive | [`validation_ihm.html`](validation_ihm.html) |
| Export JSON IHM | [`validation_ihm.json`](validation_ihm.json) (généré depuis le HTML) |
| Inputs de test | [`inputs/`](inputs/) |
| Outputs de référence | [`outputs_reference/`](outputs_reference/) |
| Outputs réels | [`outputs_reels/`](outputs_reels/) |
| Log exécution | [`outputs_reels/run_log.json`](outputs_reels/run_log.json) |
| Rapport diff | [`outputs_reels/diff_report.md`](outputs_reels/diff_report.md) |
| Pré-rapport d'audit (correction bugs) | (historique conversation) |
| Rapport de build EXE | [`../build/build_report.md`](../build/build_report.md) |

---

## 8. Procédure de rejeu

### Génération initiale des références (à faire une fois sur la version validée)
```bat
cd D:\#Bureau\AutoBook
python test\scripts\run_tests.py --as-reference --clean
```

### Campagne de tests (à chaque release)
```bat
cd D:\#Bureau\AutoBook

REM 1. Exécution automatisée des inputs
python test\scripts\run_tests.py --clean

REM 2. Comparaison avec les références
python test\scripts\compare_outputs.py

REM 3. Validation manuelle de l'IHM
start test\validation_ihm.html

REM 4. Remplir matrice_tests.xlsx et le présent rapport
```

### Régénération des inputs (si besoin)
```bat
python test\scripts\_generate_inputs.py
```

### Régénération de la matrice vierge (perte de saisies !)
```bat
python test\scripts\_generate_matrix.py
```

---

## 9. Signatures

| Rôle | Nom | Signature | Date |
|---|---|---|---|
| Testeur | `[à compléter]` | | |
| Responsable QA | `[à compléter]` | | |
| Chef de projet | `[à compléter]` | | |
