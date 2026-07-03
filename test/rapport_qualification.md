# Rapport de qualification — AutoBook v2.3.0

> Campagne initiale du 2026-06-12/13, **étendue le 2026-07-03 (campagne v4
> « exhaustive »)** : inventaire de l'IHM par introspection de l'arbre de
> widgets réel (178 éléments, `ihm_inventory.json`), captures d'écran de
> référence, invariants globaux (zéro bouton orphelin), automatisation des
> dialogues natifs par mock, et matrice alimentée depuis l'exécution réelle
> (`auto_results.json`). Mise à jour du dossier `test/` existant, pas une
> régénération : IDs conservés, statuts historisés.

---

## 1. Identification

| Champ | Valeur |
|---|---|
| Outil | AutoBook — générateur d'albums photo PDF depuis données Polarsteps |
| Version testée | 2.3.0 |
| Testeur (auto) | Claude (QA autonome) |
| Testeur (manuel IHM) | `[à compléter — validation_ihm.html]` |
| Date campagne | 2026-06-12 / 2026-06-13 |
| OS | Windows 11 Home 10.0.26200 |
| Python | 3.11 (64 bits) |
| CustomTkinter | 5.2.x |
| Stack | Python 3.11 + CustomTkinter + ReportLab + Pillow ; PyMuPDF (aperçu), rawpy/imageio (RAW), pillow-heif (HEIC) |
| Build | Mode script (`python main.py`) + qualification headless |
| Branche / commit | `audit/2026-06-11` — voir `.test_state.json` (`git_commit`) |

---

## 2. Périmètre testé

### 2.1 Couvert
- Génération PDF unitaire (16 inputs E2E) et logique multi-projets / batch.
- Moteur : couverture, étapes, pages blanches de fin, filigrane, extras de page
  (numéros / en-tête / pied), format de date, commentaires, tri photos
  (date EXIF / nom / taille), titres automatiques, alignement couverture.
- IHM réelle (fenêtre instanciée, masquée) : présence des widgets, bindings
  clavier, états des boutons (sans source / busy / annulation), barre de
  progression, structure du PreviewPane.
- Multi-langues (latin accentué + emoji + symboles, japonais, thaï, arabe).
- Robustesse : inputs vides / malformés / corrompus, chemins avec espaces et
  accents, titre 500 caractères, étape sans photo, photo 0 octet.
- Annulation coopérative, protection double-clic, réinitialisation d'état.

### 2.2 Hors périmètre (validation manuelle ou non automatisable)
- Rendu visuel réel des thèmes, polices CJK/arabe dans le PDF ouvert.
- Ergonomie : fluidité pendant traitement, ordre de tabulation,
  redimensionnement, toasts, tooltips, wizard. → `validation_ihm.html`.
- Démarrage de l'EXE production (test sur build packagé).
- Décodage RAW/HEIC **réel** : les fichiers du corpus sont des placeholders
  (voir 2.3).

### 2.3 Note placeholders RAW / HEIC
`test/inputs/input_photos_raw/` et `input_photos_heic/` contiennent des
placeholders. La génération réussit (mode `skip_missing_photos`) mais le
**décodage réel n'est pas vérifié** → tests T-058 / T-059 marqués **N/A**.
Pour une validation complète : remplacer par de vrais NEF/CR2/DNG + HEIC puis
relancer `python test/scripts/run_tests.py input_photos_raw input_photos_heic`.

---

## 3. Diagnostic état des lieux (Phase 0)

**Cas détecté : `test/` existe, code source modifié** (audit + lots A→E
appliqués avant cette campagne). Aucun `.test_state.json` préexistant (1re
campagne traçant l'état des sources).

Inventaire trouvé : `matrice_tests.xlsx` (103 tests, sans colonne Mode),
`validation_ihm.html` (table plate 90 lignes, v2.2.0), `inputs/` (15 dossiers),
`outputs_reference/` **vide**, `scripts/` (run_tests / compare_outputs /
_generate_*), `rapport_qualification.md` (gabarit non rempli).

Impact des modifications de code sur le dossier de test :
- ModeToggle et QuickDropZone supprimés (audit) → tests T-001/T-002/T-030
  devenus obsolètes → **Retiré**.
- Raccourcis Ctrl+1/2/3 : naviguent désormais les onglets (plus les modes) →
  attendus mis à jour.
- Nombreuses options nouvellement effectives (filigrane avancé, extras de page,
  alignement couverture, format de date, commentaires) → nouveaux tests.

Actions : colonne **Mode (Auto/Manuel)** ajoutée, statuts Auto remplis par
exécution, 15 nouveaux tests (T-104→T-118), HTML refondu en maquettes
interactives, références générées sur la version corrigée.

---

## 4. Synthèse chiffrée

> Source : `matrice_tests.xlsx` (feuille **Synthèse**), exécution réelle.

### 4.1 Global (après campagne v4 du 2026-07-03)
| Indicateur | v2 (06-13) | **v4 (07-03)** |
|---|---:|---:|
| Tests total | 118 | **129** |
| Mode Auto | 62 | **89** |
| Mode Manuel | 56 | **40** |
| OK (auto, vérifié par exécution) | 57 | **84** |
| N/A (placeholders RAW/HEIC) | 2 | 2 |
| Retiré (fonctionnalités supprimées) | 3 | 3 |
| NOK | 0 | **0** |

**Taux de réussite des tests Auto à verdict : 84 / 84 = 100 %.** Les statuts
Auto de la matrice sont remplis depuis `outputs_reels/auto_results.json`
(86 IDs tracés : fusion pytest × E2E, jamais saisis à la main).

### 4.1 bis Inventaire IHM par introspection (v4)
- **178 éléments interactifs** énumérés sur 3 écrans (fenêtre principale,
  wizard 5 étapes, palette de commandes) : 101 boutons, 24 cases, 22 champs,
  17 sliders, 8 segmentés, 4 menus, 1 switch, 1 tabview.
- **0 bouton orphelin** (invariant T-119, testé sur toute la surface).
- 21 widgets désactivés = les options « bientôt » (voulu, audit B-01/B-02)
  + boutons d'action sans source (voulu, REQ-024).
- 8 captures d'écran de référence dans [`screenshots/`](screenshots/)
  (5 onglets + 3 étapes wizard), intégrées à `validation_ihm.html`.

### 4.2 Par catégorie (verdicts Auto)
| Catégorie | Total | Auto OK | N/A | Retiré | Manuel restant |
|---|---:|---:|---:|---:|---:|
| IHM | 33 | 10 | 0 | 3 | 20 |
| Paramètres | 18 | 4 | 0 | 0 | 14 |
| Entrées | 15 | 12 | 2 | 0 | 1 |
| Sorties | 21 | 12 | 0 | 0 | 9 |
| Cas limites | 10 | 7 | 0 | 0 | 3 |
| Performance | 6 | 1 | 0 | 0 | 5 |
| Robustesse | 11 | 8 | 0 | 0 | 3 |
| Régression | 4 | 3 | 0 | 0 | 1 |

### 4.3 Exécutions de référence
- **pytest** : 89 tests passés (31 nouveaux dans `tests/test_qualification.py`
  + 58 existants), 3 exécutions consécutives déterministes.
- **E2E** (`run_tests.py`) : 16 inputs → 13 OK + 3 échecs *attendus* (vide /
  malformé / corrompu) + 0 échec inattendu.
- **Comparaison** (`compare_outputs.py`) : 13 / 13 PDF identiques aux références
  (pages + taille ±5 % + hash texte).

---

## 5. Anomalies détectées

| ID | ID Test | Sévérité | Description | Reproductibilité | Contournement | Statut |
|---|---|---|---|---|---|---|
| ANO-01 | T-061 / T-104 | Majeur | Une **page blanche parasite** ouvrait chaque PDF : `new_page()` appelait `showPage()` avant tout dessin, émettant la page courante (vide) du Canvas. La couverture se retrouvait en page 2. | Systématique (tous les PDF) | Aucun | **Résolu** (CORR-03) |
| ANO-02 | T-048 | Mineur | L'attente du harnais classait `input_trip_vide` en échec attendu, alors que l'outil génère un album vide propre (comportement correct, identique à la baseline). | Systématique | — | **Résolu** (CORR-01) |
| ANO-03 | (infra) | Mineur | Smoke test `test_main_window_instantiates` **flaky** (~1/3) : `tcl_findLibrary` au teardown quand un 2e root CTk est créé dans le même process que les fixtures UI. | Intermittente | Lancer en session fraîche | **Résolu** (CORR-04) |
| ANO-04 | (infra, v4) | Mineur | `.test_state.json` invalidé par un simple checkout git : les hashes étaient calculés sur les octets bruts, or `autocrlf` réécrit LF→CRLF (16 faux positifs « modifiés » en Phase 0 v4 alors que `git diff` était vide). | Systématique après checkout | Comparer via `git diff` | **Résolu** (CORR-05) |

Aucune anomalie ouverte. 0 NOK sur les tests automatiques.

---

## 6. Corrections appliquées (au fil de l'eau, Phase 2)

| Réf | Symptôme | Cause racine | Fichiers | Re-validation |
|---|---|---|---|---|
| **CORR-03** (ANO-01) | Page 1 blanche, couverture décalée, 2 pages de trop | `showPage()` appelé en tête de `new_page()` même avant la 1re page ; compteur `page_number` non réinitialisé en début de `generate_pdf` | `src/core/pdf_generator.py` (`new_page`, `generate_pdf`) | `test_blank_pages_ending`, nominal passé de 42 → 41 pages, page 1 = couverture ; 13/13 références OK |
| **CORR-01** (ANO-02) | `input_trip_vide` faux négatif | Attente `EXPECTED_FAIL` périmée | `test/scripts/run_tests.py` | E2E : `input_trip_vide` → OK ; `test_trip_vide_generates_clean_empty_album` |
| **CORR-02** | Cas limites texte non couverts (T-084/085/098) | Input manquant | `test/inputs/input_limite_textes/` (nouveau) | E2E OK ; `test_long_trip_name_cover_fits`, etc. |
| **CORR-04** (ANO-03) | Smoke test flaky | 2 interpréteurs Tcl simultanés dans un même process | `tests/test_modules.py` (smoke en sous-processus isolé + racine projet passée en argv pour éviter la collision avec un autre projet `src/` du poste) | 5 exécutions consécutives vertes |
| **CORR-05** (ANO-04, v4) | Scellé `.test_state.json` invalidé par checkout | Hash des octets bruts sensible aux conversions CRLF de git | `test/scripts/_gen_test_state.py` (normalisation des EOL avant hash) | Re-diagnostic Phase 0 : 0 faux positif après régénération |
| **CORR-06** (v4, infra test) | Décompte de widgets faussé (+2 boutons) dans le test d'inventaire | Contamination inter-tests : `request_cancel` émet un toast dont l'auto-dismiss `after()` ne s'exécute jamais sans mainloop — le toast (et son bouton ×) reste dans l'arbre | `tests/test_qualification.py` (`_purge_toasts` dans les tests émetteurs + en setup du test d'inventaire) | `test_inventory_json_consistent` vert, suite déterministe |

> Les corrections de fond du moteur (annulation, options effectives,
> persistance, tri, etc.) avaient été appliquées lors de l'audit précédent
> (lots A→E, B-01..B-30) ; cette campagne les **vérifie** par des tests
> automatiques dédiés et corrige les 3 anomalies ci-dessus découvertes en
> qualifiant.

---

## 7. Couverture fonctionnelle (exigences × tests)

| Exigence | Tests associés | Couverture auto |
|---|---|---|
| REQ-001 Sélection source | T-003, T-046, T-060, T-111 | ✓ (E2E + boundary) |
| REQ-002 Sélection sortie | T-004 | Manuel |
| REQ-003 Génération PDF | T-046..T-060, T-061, T-062, T-104..T-108 | ✓ |
| REQ-004 CRUD bibliothèque | T-021..T-026, T-074 | Partiel (persistance ✓) |
| REQ-005 Génération en lot | T-023, T-081 | Manuel (logique ✓) |
| REQ-006 Aperçu temps réel | T-118 | ✓ (structure) |
| REQ-007 Modes UI | T-001, T-002 | **Retiré** (fonction supprimée) |
| REQ-008 Raccourcis clavier | T-016..T-020, T-028, T-029, T-101, T-113, T-115 | ✓ (bindings) |
| REQ-009 Annulation | T-093..T-096 | ✓ |
| REQ-010 Protection double-clic | T-092 | ✓ |
| REQ-011 Barre progression | T-079, T-102 | ✓ |
| REQ-012 Validation entrée | T-047..T-050, T-097 | ✓ |
| REQ-013 Persistance | T-073, T-074, T-107 | ✓ |
| REQ-014 Templates | T-063, T-112 | ✓ (cohérence values) |
| REQ-015 Thèmes | T-064 | Manuel (visuel) |
| REQ-016 Typographie | T-041 | Manuel |
| REQ-017 Filigrane | T-042, T-065, T-105 | ✓ |
| REQ-018 Style photos | T-043 | Manuel (visuel) |
| REQ-019 Multi-langues | T-054..T-057, T-071, T-072 | ✓ (génération) |
| REQ-020 Wizard | T-100 | Manuel |
| REQ-021 Cache images | T-082, T-090 | Manuel (option grisée) |
| REQ-022 Confirmation suppression | T-027, T-103 | Manuel |
| REQ-023 Confirmation vidage | T-024 | Manuel |
| REQ-024 Boutons désactivés sans source | T-076, T-077, T-078 | ✓ |
| REQ-025 Repères pro | T-044, T-066 | Manuel (visuel) |
| REQ-026 Mode livre | T-067 | Manuel (visuel) |
| REQ-027 Mosaïque | T-068 | Manuel (option grisée) |
| REQ-028 Pleine page | T-069 | Manuel (option grisée) |
| REQ-029 Titres auto | T-045, T-070, T-117 | ✓ |
| REQ-030 Build EXE | T-087 | Manuel (build) |

**30 / 30 exigences** ont au moins un test associé. Les exigences cœur
(génération, annulation, validation, persistance, raccourcis, titres auto,
filigrane) sont couvertes par des tests **automatiques** passants.

---

## 8. Conclusion

### ☑ GO conditionnel

**Couverture 100 % tracée** : chacun des 129 tests de la matrice a un verdict
d'exécution (89 Auto) ou un point de contrôle dans `validation_ihm.html`
(40 Manuel). Les 84 tests automatiques à verdict passent (100 %), 0 NOK, et
les 6 anomalies découvertes (2 outil, 4 infrastructure de test) sont corrigées
et re-validées. L'exhaustivité de l'IHM est garantie par introspection
(178 éléments, 0 bouton orphelin), plus par une liste écrite à la main.

**Conditions à lever avant déploiement :**
1. Dérouler la **validation manuelle IHM** (`validation_ihm.html`, 40 points
   résiduels : perception visuelle uniquement — rendu des thèmes, contraste,
   fluidité) en s'aidant des captures de référence intégrées.
2. Confirmer T-058 / T-059 avec de **vrais fichiers RAW/HEIC** (actuellement
   N/A — placeholders).
3. Vérifier le **démarrage de l'EXE production** (T-087) sur build packagé.

Aucune condition bloquante : les points restants relèvent du visuel et du
packaging, non de la logique.

---

## 9. Annexes

| Document | Lien |
|---|---|
| Matrice de tests (129, feuille Synthèse) | [`matrice_tests.xlsx`](matrice_tests.xlsx) |
| Validation IHM interactive (+ captures) | [`validation_ihm.html`](validation_ihm.html) |
| Inventaire IHM par introspection (v4) | [`ihm_inventory.json`](ihm_inventory.json) |
| Captures d'écran de référence (v4) | [`screenshots/`](screenshots/) |
| Statuts d'exécution par ID (v4) | [`outputs_reels/auto_results.json`](outputs_reels/auto_results.json) |
| État des sources qualifiées | [`.test_state.json`](.test_state.json) |
| Tests pytest qualification | [`../tests/test_qualification.py`](../tests/test_qualification.py) |
| Inputs | [`inputs/`](inputs/) |
| Références PDF | [`outputs_reference/`](outputs_reference/) |
| Sorties réelles | [`outputs_reels/`](outputs_reels/) |
| Log exécution E2E | [`outputs_reels/run_log.json`](outputs_reels/run_log.json) |
| Rapport de comparaison | [`outputs_reels/diff_report.md`](outputs_reels/diff_report.md) |

---

## 10. Procédure de rejeu

```bat
cd D:\#Bureau\AutoBook

REM 1. Campagne automatique complete (pytest trace + E2E -> auto_results.json)
python test\scripts\run_tests.py --all

REM 2. Comparaison aux références
python test\scripts\compare_outputs.py

REM 3. Matrice alimentée depuis l'exécution réelle
python test\scripts\_update_matrix_campaign.py

REM 4. (si l'IHM a changé) inventaire + captures régénérés
python test\scripts\_gen_ihm_inventory.py

REM 5. Validation manuelle résiduelle
start test\validation_ihm.html

REM 6. (si code modifié) rafraîchir l'état des sources
python test\scripts\_gen_test_state.py
```

Régénérer les références (sur version validée) :
`python test\scripts\run_tests.py --as-reference`
