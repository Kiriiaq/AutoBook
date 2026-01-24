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
python gui.py
```

---

## Fonctionnalités

### Formats et Mise en Page

| Option | Valeurs |
|--------|---------|
| **Formats de page** | A3, A4, A5, Letter, Legal, 10x15cm, 13x18cm, 15x21cm, 20x30cm, 20x20cm, 30x30cm |
| **Orientation** | Portrait / Paysage |
| **Photos par page** | 1-9 (disposition automatique) |
| **Marges** | 3-50mm (ajustables par slider) |
| **Espacement photos** | 0-20mm |

### Thèmes et Style

| Thème | Description |
|-------|-------------|
| Neutre | Noir et blanc, professionnel |
| Classique | Bleu marine et or |
| Moderne | Gris anthracite et bleu |
| Nature | Vert forêt |
| Élégant | Violet royal |
| Minimaliste | Gris épuré |
| Vintage | Marron sépia |
| Océan | Bleu turquoise |
| Nuit | Bleu nuit profond |

### Templates Prédéfinis

| Template | Format | Photos/page | Description |
|----------|--------|-------------|-------------|
| **Voyage** | A4 Paysage | 2 | Album de voyage aéré |
| **Familial** | A4 Portrait | 4 | Album classique, mode livre |
| **Événement** | 20x30cm | 2 | Mariage, anniversaire |
| **Portfolio** | A3 | 1 | Professionnel, repères de coupe |
| **Carré Instagram** | 20x20cm | 1 | Style réseaux sociaux |

### Typographie

| Paramètre | Plage | Description |
|-----------|-------|-------------|
| Titre | 14-48pt | Nom du voyage |
| Sous-titre | 10-36pt | Lieux, dates |
| Corps | 8-24pt | Descriptions |
| Légende | 6-18pt | Sous les photos |
| Colonnes texte | 1-3 | Disposition du texte |
| Interligne | 1.0-2.5 | Espacement des lignes |

### Options d'Impression

- **Repères de marge** : Zone de sécurité pour l'impression
- **Repères de coupe** : Coins pour la découpe professionnelle
- **Marques de fond perdu** : Pour l'impression avec débord
- **Mode livre** : Marges alternées gauche/droite pour la reliure

### Style des Photos (Section repliable)

| Paramètre | Plage | Description |
|-----------|-------|-------------|
| Bordure | 0-10px | Épaisseur du cadre |
| Couleur bordure | Hex | Code couleur (#000000) |
| Coins arrondis | 0-30px | Rayon des angles |
| Ombre portée | Oui/Non | Effet de profondeur |

### Filigrane (Section repliable)

| Paramètre | Plage | Description |
|-----------|-------|-------------|
| Texte | Libre | Ex: © Mon Album 2024 |
| Opacité | 10-100% | Transparence |
| Taille | 12-72pt | Taille de police |

### Contenu et Organisation (Section repliable)

| Paramètre | Options | Description |
|-----------|---------|-------------|
| Grouper par | step/date/location | Méthode de regroupement |
| Format date | %d/%m/%Y, etc. | Affichage des dates |
| Table des matières | Oui/Non | Navigation PDF |
| Commentaires | Oui/Non | Afficher commentaires Polarsteps |
| Mosaïque intelligente | Oui/Non | Disposition adaptative |

### Qualité et Performance (Section repliable)

| Paramètre | Options | Description |
|-----------|---------|-------------|
| Qualité PDF | high/medium/low | Compression images |
| Qualité cache | 50-100% | JPEG en cache |
| Utiliser cache | Oui/Non | Accélère les regénérations |
| Cœurs CPU | 1-16 | Parallélisation |

### Titres Automatiques (Section repliable) - NOUVEAU v2.3.0

Génération intelligente des titres de sections à partir des noms de dossiers.

| Paramètre | Options | Description |
|-----------|---------|-------------|
| Activer | Oui/Non | Active l'analyse automatique |
| Template | Prédéfinis | Lieu et Date, Date et Lieu, Type et Lieu, etc. |
| Template personnalisé | Variables | `{Lieu} — {Date}`, `{Type} {Lieu}`, etc. |
| Template secours | Variables | Utilisé si l'analyse échoue |
| Supprimer indices | Oui/Non | Retire les préfixes 01_, 001_, etc. |
| Normaliser dates | Oui/Non | 2024_01_15 → 15 Janvier 2024 |
| Capitaliser | Oui/Non | Met en majuscule les mots |

**Variables disponibles :**
- `{Lieu}` / `{Location}` - Nom du lieu extrait
- `{Date}` - Date formatée (jour mois année)
- `{Type}` / `{Event}` - Type d'événement (Voyage, Weekend, Vacances, etc.)
- `{Année}` / `{Year}` - Année seule
- `{Mois}` / `{Month}` - Mois seul
- `{Nom}` / `{Name}` - Nom original du dossier

**Exemples de parsing :**
```
2024_01_15_Voyage_Islande    → Islande — 15 Janvier 2024 (90% confiance)
Weekend_Strasbourg_2023_09   → Strasbourg — Septembre 2023 (80% confiance)
Vacances_Ski_Le_Casset       → Vacances Ski Le Casset (70% confiance)
01_Paris                     → Paris (40% confiance)
```

**Types d'événements reconnus :**
Voyage, Vacances, Weekend, Ski, Randonnée, Mariage, Anniversaire, Noël, Festival, Concert, Exposition, Musée, Plage, Camping, Road Trip, City Trip

### Formats Images Supportés

| Format | Extension | Notes |
|--------|-----------|-------|
| JPEG | .jpg, .jpeg | Standard |
| PNG | .png | Avec transparence |
| HEIC | .heic, .heif | Apple (iOS) |
| RAW | .nef, .cr2, .arw, .dng | Appareils pro |

### Support Multi-Langues

| Langue | Police | Détection |
|--------|--------|-----------|
| Français/Anglais | DejaVuSans | Par défaut |
| Thaï | NotoSansThai | Unicode U+0E00-0E7F |
| Japonais | NotoSansCJKjp | Hiragana, Katakana, Kanji |
| Chinois | NotoSansSC | CJK Unifié |
| Coréen | NotoSansKR | Hangul |
| Arabe | NotoSansArabic | RTL supporté |
| Hindi | NotoSansDevanagari | Devanagari |

---

## Interface

L'interface moderne (CustomTkinter) est organisée en sections :

### Sections Principales (toujours visibles)
- **📁 Source de données** : Dossier Polarsteps + image couverture
- **💾 Fichier de sortie** : Chemin du PDF
- **📐 Mise en page** : Format, orientation, photos/page, marges
- **🖼️ Options photos** : Couverture, tri, photos manquantes
- **🎨 Templates prédéfinis** : Application d'un template + thème couleurs
- **✏️ Typographie** : Tailles de police, alignement, colonnes
- **🖨️ Options d'impression** : Repères, mode livre
- **⚡ Performance** : Cœurs CPU
- **📐 Alignement des photos** : Position horizontale/verticale

### Sections Avancées (repliables)
- **🎨 Style des photos** : Bordures, ombres, coins arrondis
- **💧 Filigrane** : Texte, opacité, taille
- **📋 Contenu et organisation** : Groupement, TDM, commentaires
- **⚙️ Qualité et cache** : Qualité PDF, gestion du cache
- **🏷️ Titres automatiques** : Génération intelligente depuis les noms de dossiers

Chaque section dispose d'un **bouton ↺** pour réinitialiser ses valeurs par défaut.

---

## Structure du Projet

```
AutoBook/
├── gui.py                      # Interface graphique principale (CustomTkinter)
├── __init__.py                 # Package metadata
├── __main__.py                 # Point d'entrée CLI/GUI
├── requirements.txt            # Dépendances Python
├── LICENSE                     # Licence double (AGPL + Commercial)
├── README.md                   # Ce fichier
├── AutoBook.spec               # Build PyInstaller (release)
├── AutoBook_Debug.spec         # Build PyInstaller (debug)
├── ico/                        # Icônes de l'application
│   ├── icon full.ico
│   ├── icon full.png
│   ├── icon simple.ico
│   └── icon simple.png
└── src/
    ├── cli.py                  # Interface ligne de commande (Click)
    ├── config/
    │   ├── settings.py         # Classe Settings (40+ paramètres)
    │   └── themes.py           # Thèmes couleurs (9) + Templates (5)
    ├── core/
    │   ├── pdf_generator.py    # Moteur de génération PDF
    │   ├── models.py           # Modèles de données (Trip, Step, etc.)
    │   ├── layouts.py          # Calcul des grilles photos
    │   ├── font_manager.py     # Gestion polices multi-langues
    │   ├── comments.py         # API Polarsteps commentaires
    │   ├── pdf_styling.py      # Utilitaires de style PDF
    │   └── fonts/              # Polices TTF/OTF embarquées
    ├── utils/
    │   ├── date_utils.py            # Parsing timestamps
    │   ├── path_utils.py            # Manipulation chemins
    │   ├── image_cache.py           # Cache images MD5
    │   ├── json_utils.py            # Lecture/écriture JSON
    │   └── folder_title_generator.py # Génération automatique de titres (NEW v2.3)
    └── data/
        └── config.example.json # Exemple de configuration
```

---

## Build (Exécutable)

### Version Release (sans console)
```bash
pyinstaller --clean AutoBook.spec
# Sortie: dist/AutoBook.exe
```

### Version Debug (avec console)
```bash
pyinstaller --clean AutoBook_Debug.spec
# Sortie: dist/AutoBook_Debug.exe
```

### Dépendances de build
```bash
pip install pyinstaller
```

---

## Configuration

Les paramètres sont sauvegardés dans `~/.album_maker_config.json` et rechargés automatiquement au démarrage.

### Exemple de configuration
```json
{
    "page_format": "A4",
    "landscape_mode": true,
    "photos_per_page": 2,
    "theme_name": "Classique",
    "page_margin": 20,
    "photo_spacing": 8,
    "pdf_quality": "high",
    "include_cover": true,
    "book_mode": false
}
```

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

### Convention de commits
- `feat:` Nouvelle fonctionnalité
- `fix:` Correction de bug
- `docs:` Documentation
- `style:` Formatage
- `refactor:` Refactoring
- `perf:` Performance

---

## Changelog

### v2.2.0 (Janvier 2025)
- **Nouvelles sections IHM** : Style photos, Filigrane, Contenu, Qualité
- **Sections repliables** : Interface plus claire avec paramètres avancés
- **Infobulles** : Documentation intégrée pour chaque paramètre
- **Nouveaux paramètres** : 20+ paramètres exposés dans l'IHM
  - Style photos : bordures, ombres, coins arrondis
  - Filigrane : texte, opacité, taille
  - Organisation : groupement, TDM, commentaires
  - Qualité : PDF, cache, performance
- **Marques de fond perdu** : Pour impression professionnelle
- **Gestion du cache** : Bouton vider le cache, qualité configurable

### v2.1.0 (Décembre 2024)
- Interface CustomTkinter moderne
- Boutons de réinitialisation par panneau
- Centrage photos amélioré (horizontal + vertical)
- Support colonnes texte (1-3)
- Correction chevauchement 3 photos portrait

### v2.0.0
- Templates prédéfinis (Voyage, Familial, Événement, Portfolio)
- Support HEIC/RAW
- Mosaïque intelligente
- Mode sombre, mode livre

### v1.0.0
- Support multi-langues (7 langues)
- 8 thèmes couleurs
- Cache images

---

## Build Executables

```bash
pip install -e ".[dev]"

# Release (no console window)
pyinstaller --onefile --noconsole --name "autobook-release" --icon "ico/icon simple.ico" --add-data "ico;ico" --add-data "src;src" gui.py

# Debug (with console)
set AUTOBOOK_DEBUG=1
pyinstaller --onefile --console --debug=all --name "autobook-debug" --icon "ico/icon simple.ico" --add-data "ico;ico" --add-data "src;src" gui.py
```

## Development

```bash
pip install -e ".[dev]"
ruff check .
pytest --tb=short -q
```

## Support

- **Issues** : [GitHub Issues](https://github.com/Kiriiaq/AutoBook/issues)
- **Email** : manugrolleau48@gmail.com
- **Ko-fi** : [![Ko-fi](https://img.shields.io/badge/Ko--fi-Soutenir-ff5e5b?logo=ko-fi)](https://ko-fi.com/kiriiaq)

---

**Requis** : Python 3.11+ | **Dépendances** : reportlab, Pillow, customtkinter, tqdm, pillow-heif (optionnel), rawpy (optionnel)
