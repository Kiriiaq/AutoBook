# _archive — code retiré lors de l'audit du 2026-06-11

Conformément à la règle « jamais de suppression définitive », tout le code
mort identifié par l'audit (section 4 du rapport, IDs M-xx) est déplacé ici
au lieu d'être supprimé. Rien dans ce dossier n'est importé par
l'application.

| Élément | Origine | Raison (réf. audit) |
|---|---|---|
| `core/comments.py` | `src/core/comments.py` | M-01 — `StepCommentsEnricher` jamais importé (les commentaires sont désormais lus depuis `trip.json`, cf. B-09) |
| `core/pdf_generator_dead_code.py.txt` | extraits de `src/core/pdf_generator.py` | M-05 — moteur de mise en page jamais appelé (~400 lignes) + bloc inatteignable B-18 |
| `utils/validators.py` | `src/utils/validators.py` | M-02 — module jamais importé |
| `ui_components/group_card.py` | `src/ui/components/` | M-03 — composant jamais instancié |
| `ui_components/quick_drop_zone.py` | `src/ui/components/` | M-03 — idem |
| `ui_components/smart_slider.py` | `src/ui/components/` | M-03 — idem |
| `ui_components/mode_toggle.py` | `src/ui/components/` | M-03 — le mode UI Débutant/Avancé/Expert a été abandonné |
| `ui_components/choice_presets_dead.py` | extraits de `src/ui/components/choice_presets.py` | M-04 — listes de choix jamais affichées (orientation, style couverture, filtres, styles photo, modes layout) |
| `modules/` | `src/modules/` | M-07 — package vide |
| `docs/PROMPT_REFONTE_IHM_V2.md` | `docs/` | M-14 — prompt de refonte déjà exécutée |
| `worktrees/` | `.claude/worktrees/` | M-11 — vestige de worktree avec arborescence périmée (`src/gui/`) |

Pour réintégrer un élément : le déplacer vers son chemin d'origine et
rebrancher les imports correspondants.

## Sauvegardes de versions complètes (locales, non versionnées)

Les dossiers `AutoBook Polarstep - Version 1.0 - 2025 12 03/` et
`AutoBook - Version 2.2 - 2026 01 21/` sont des instantanés complets des
anciennes versions, conservés **sur disque uniquement** (exclus de git :
~70+ Mo chacun, polices et données incluses). L'historique de ces versions
reste par ailleurs retraçable via les commits git antérieurs.
