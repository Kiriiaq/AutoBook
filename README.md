# AutoBook v2.3.0

[![License](https://img.shields.io/badge/License-Dual%20(AGPL--3.0%20%2B%20Commercial)-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-2.3.0-brightgreen.svg)](#changelog)
[![Python](https://img.shields.io/badge/Python-3.11+-yellow.svg)](https://python.org)

**Générateur professionnel d'albums photo PDF depuis les données Polarsteps.**

---

## Installation

### Windows (Exécutable)
Téléchargez [AutoBook.exe](https://github.com/Kiriiaq/AutoBook/releases) (~20 MB)

### Python (Développement)
```bash
git clone https://github.com/Kiriiaq/AutoBook.git
cd AutoBook
pip install -r requirements.txt
python main.py
```

### Ligne de commande
```bash
pip install -e .
album-maker --input <dossier_polarsteps> --output album.pdf [--portrait] [--no-cover]
```

---

## Fonctionnalités

> Note (audit 2026-06) : quelques options visibles dans l'interface sont
> marquées « (bientôt) » et grisées — elles apparaissent dans l'aperçu mais
> ne sont pas encore appliquées au PDF final (effets photo, couleurs de
> titre, cadre décoratif, groupement par date/lieu, table des matières,
> qualité PDF/cache).

### Formats et Mise en Page

| Option | Valeurs |
|--------|---------|
| **Formats de page** | A3, A4, A5, Letter, Legal, 10x15cm, 13x18cm, 15x21cm, 20x30cm, 20x20cm, 30x30cm, 21x10cm, 30x15cm |
| **Orientation** | Portrait / Paysage |
| **Photos par page** | 1-9 (disposition automatique) |
| **Marges** | 3-50mm (ajustables par slider) |
| **Espacement photos** | 0-20mm |
| **Extras de page** | Numéros de page, en-tête, pied de page |
| **Alignement couverture** | Position H/V dédiée pour la photo de page 1 |

### Thèmes (9)

Neutre, Classique, Moderne, Nature, Élégant, Minimaliste, Vintage, Océan, Nuit — sélection visuelle par cartes avec aperçu des couleurs.

### Templates Prédéfinis

| Template | Format | Photos/page | Description |
|----------|--------|-------------|-------------|
| **Voyage** | A4 Paysage | 2 | Album de voyage aéré |
| **Familial** | A4 Portrait | 4 | Album classique, mode livre |
| **Événement** | 20x30cm | 2 | Mariage, anniversaire |
| **Portfolio** | A3 | 1 | Professionnel, repères de coupe |
| **Carré Instagram** | 20x20cm | 1 | Style réseaux sociaux |

### Typographie

Tailles de police (titre, sous-titre, corps, légende), alignement (gauche/centre/droite/justifié), colonnes de texte (1-3), interligne (1.0-2.5), 10 presets prédéfinis + presets personnels persistés.

### Impression professionnelle

Repères de marge, repères de coupe, marques de fond perdu, mode livre (marges alternées pour reliure), export d'une fiche imprimeur HTML.

### Style des photos

Bordure (épaisseur + couleur via palette visuelle), coins arrondis, ombre portée.

### Filigrane

Texte, opacité, taille, position (5 ancrages), rotation, couleur, gras/italique — avec aperçu en direct.

### Titres automatiques

Génération des titres de sections à partir des noms de dossiers (opt-in) :
templates `{Lieu} — {Date}`, `{Type} {Lieu}`…, nettoyage des indices
numériques, normalisation des dates, capitalisation. Exemples :

```
2024_01_15_Voyage_Islande    → Islande — 15 Janvier 2024
Weekend_Strasbourg_2023_09   → Strasbourg — Septembre 2023
01_Paris                     → Paris
```

### Multi-projets

Bibliothèque de projets persistée (`~/.autobook/projects.json`) : créer,
dupliquer, renommer, supprimer, et **générer tous les projets prêts en lot**
(annulable à tout moment avec Échap).

### Formats d'images

JPEG, PNG, GIF, BMP, TIFF, **HEIC/HEIF** (Apple), **RAW** (NEF, CR2, CR3, ARW, DNG, ORF, RW2, PEF, SRW, RAF — conversion automatique).

### Multi-langues

Détection automatique et téléchargement des polices Noto : thaï, japonais, chinois, coréen, arabe, hébreu, hindi (+ DejaVu pour l'européen).

### Raccourcis clavier

| Raccourci | Action |
|-----------|--------|
| `Ctrl+K` | Palette de commandes |
| `Ctrl+G` | Générer l'album |
| `Ctrl+Shift+G` | Générer tous les projets |
| `Ctrl+N` | Nouveau projet |
| `Ctrl+S` | Sauver la configuration |
| `Ctrl+B` | Replier/déplier la sidebar |
| `F1`–`F5` / `Ctrl+1..3` | Naviguer entre les onglets |
| `Échap` | Annuler la génération en cours |

---

## Structure du Projet

```
AutoBook/
├── main.py                     # Point d'entrée GUI (splash + AlbumMakerGUI)
├── build.py                    # Build PyInstaller (full / light / debug)
├── requirements.txt            # Dépendances Python
├── pyproject.toml              # Packaging + ruff + pytest
├── assets/icons/icon.ico       # Icône de l'application
├── docs/                       # Documentation (checklist de test, releases, exemple de config)
├── src/
│   ├── __init__.py             # __version__
│   ├── cli.py                  # CLI (click) : album-maker
│   ├── config/
│   │   ├── settings.py         # Classe Settings (persistance ~/.album_maker_config.json)
│   │   └── themes.py           # Thèmes couleurs (9) + templates (5)
│   ├── core/
│   │   ├── pdf_generator.py    # Moteur de génération PDF (ReportLab)
│   │   ├── models.py           # Modèles Trip / Step / commentaires
│   │   ├── project.py          # BookProject + ProjectLibrary (multi-projets)
│   │   ├── font_manager.py     # Polices multi-langues (téléchargement Noto)
│   │   └── fonts/              # Polices embarquées (DejaVu)
│   ├── ui/
│   │   ├── main_window.py      # Fenêtre principale (CustomTkinter)
│   │   └── components/         # PreviewPane, OptionCard, Stepper, sidebar, palette…
│   └── utils/                  # date_utils, path_utils, image_cache, titres auto, splash
├── tests/                      # Suite pytest (58 tests)
├── test/                       # Corpus E2E : inputs multilingues + scripts run/compare
└── _archive/                   # Code mort archivé lors de l'audit 2026-06 (jamais importé)
```

---

## Tests

```bash
# Tests unitaires
pytest --tb=short -q

# Génération E2E sur le corpus (multilingue, RAW, HEIC, cas corrompus)
python test/scripts/run_tests.py              # tous les inputs
python test/scripts/run_tests.py input_nominal
python test/scripts/_generate_inputs.py       # regénère le corpus photo (non versionné)
```

---

## Build (Exécutable)

```bash
pip install -e ".[dev]"
python build.py            # build complet, sans console (production)
python build.py --debug    # console visible (stack-traces)
python build.py --light    # onefile léger (Python requis sur la cible)
```

---

## Configuration

Les paramètres sont sauvegardés dans `~/.album_maker_config.json` (bouton
« Sauver »), les projets et presets dans `~/.autobook/`. Un exemple de
configuration est fourni dans [docs/config.example.json](docs/config.example.json).

---

## Licence

### Usage Personnel (AGPL-3.0)
- ✅ Gratuit pour usage personnel
- ✅ Gratuit pour projets éducatifs
- ✅ Gratuit pour projets open source
- ⚠️ Modifications à partager sous AGPL-3.0

### Usage Commercial
Pour intégration commerciale, SaaS, ou sans obligation de partage du code :

| Taille entreprise | Prix |
|-------------------|------|
| Petite (<10 employés) | 99€/an |
| Moyenne (10-50) | 499€/an |
| Grande (>50) | 1499€/an |

**Contact** : manugrolleau48@gmail.com

---

## Contribuer

1. Fork le projet
2. Créez une branche (`git checkout -b feature/ma-feature`)
3. Committez (`git commit -m "feat: description"`)
4. Push (`git push origin feature/ma-feature`)
5. Ouvrez une Pull Request

```bash
pip install -e ".[dev]"
ruff check .
pytest --tb=short -q
```

---

## Changelog

### v2.3.0 (Juin 2026)
- **Audit complet** : annulation réelle des générations, options non
  câblées clairement grisées, commentaires Polarsteps lus depuis trip.json,
  persistance complète des réglages, tri EXIF, CI réparée
- **Titres automatiques** : génération depuis les noms de dossiers (opt-in)
- **Rangement** : code mort archivé dans `_archive/`, lint ruff vert,
  version unifiée

### v2.2.0 (Janvier 2025)
- Nouvelles sections IHM : Style photos, Filigrane, Contenu, Qualité
- Sections repliables, infobulles, 20+ paramètres exposés
- Marques de fond perdu, gestion du cache

### v2.1.0 (Décembre 2024)
- Interface CustomTkinter moderne, boutons de réinitialisation
- Centrage photos amélioré, colonnes texte (1-3)

### v2.0.0
- Templates prédéfinis, support HEIC/RAW, mosaïque intelligente, mode livre

### v1.0.0
- Support multi-langues (7 langues), 8 thèmes couleurs, cache images

---

## Support

- **Issues** : [GitHub Issues](https://github.com/Kiriiaq/AutoBook/issues)
- **Email** : manugrolleau48@gmail.com
- **Ko-fi** : [![Ko-fi](https://img.shields.io/badge/Ko--fi-Soutenir-ff5e5b?logo=ko-fi)](https://ko-fi.com/kiriiaq)

---

**Requis** : Python 3.11+ | **Dépendances** : customtkinter, reportlab, Pillow, click — optionnelles : PyMuPDF (aperçu), rawpy/imageio (RAW), pillow-heif (HEIC)
