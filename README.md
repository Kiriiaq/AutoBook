# AutoBook

[![License](https://img.shields.io/badge/License-Dual%20(AGPL--3.0%20%2B%20Commercial)-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-2.1.0-brightgreen.svg)](#changelog)
[![Python](https://img.shields.io/badge/Python-3.11+-yellow.svg)](https://python.org)

Générateur automatique d'albums photo PDF depuis les données Polarsteps.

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

## Fonctionnalités

| Catégorie | Options |
|-----------|---------|
| **Formats** | A3, A4, A5, Letter, 10x15cm, 20x20cm carré, panoramique |
| **Langues** | Français, Anglais, Thaï, Japonais, Chinois, Indonésien |
| **Thèmes** | 8 palettes couleurs + mode sombre |
| **Mise en page** | Marges ajustables, mosaïque intelligente, 1-9 photos/page |
| **Alignement** | Horizontal (gauche/centre/droite), Vertical (haut/centre/bas) |
| **Typographie** | Tailles police ajustables, 1-3 colonnes, interligne |
| **Impression** | Repères de coupe, mode livre (reliure alternée) |
| **Images** | JPG, PNG, HEIC, RAW (NEF, CR2, ARW, DNG) |

## Templates Prédéfinis

| Template | Description |
|----------|-------------|
| **Voyage** | Paysage A4, mosaïque intelligente, 2 photos/page |
| **Familial** | Portrait, 4 photos/page, mode livre |
| **Événement** | Grand format, marges d'impression |
| **Portfolio** | A3, 1 photo/page, repères de coupe |
| **Moderne Sombre** | Fond sombre, style épuré |
| **Carré Instagram** | 20x20cm, format carré |

## Interface

L'interface moderne (CustomTkinter) dispose de :
- Cartes thématiques avec bouton de réinitialisation (↺)
- Sliders pour ajuster les valeurs numériques
- Aperçu visuel de l'alignement
- Barre de progression

## Structure du Projet

```
AutoBook/
├── gui.py                 # Interface graphique principale
├── src/
│   ├── core/
│   │   ├── pdf_generator.py   # Génération PDF
│   │   ├── models.py          # Modèles de données
│   │   ├── font_manager.py    # Gestion des polices
│   │   └── fonts/             # Polices embarquées
│   ├── config/
│   │   ├── settings.py        # Configuration
│   │   └── themes.py          # Thèmes et templates
│   └── utils/                 # Utilitaires
├── ico/                   # Icônes de l'application
└── requirements.txt       # Dépendances Python
```

## Build (Exécutable)

```bash
# Version standard
pyinstaller --clean AutoBook.spec

# Version debug (avec console)
pyinstaller --clean AutoBook_Debug.spec
```

## Support Multi-Langues

Le système détecte automatiquement la langue du contenu :

| Langue | Plage Unicode | Police |
|--------|---------------|--------|
| Thaï | U+0E00-0E7F | NotoSansThai |
| Japonais | U+3040-30FF, U+4E00-9FFF | NotoSansCJKjp |
| Chinois | U+4E00-9FFF | NotoSansSC |
| Latin | Standard | DejaVuSans |

## Licence

AutoBook utilise une **double licence** :

### Usage Personnel (AGPL-3.0)
- ✅ Gratuit pour usage personnel
- ✅ Gratuit pour projets éducatifs
- ✅ Gratuit pour projets open source
- ⚠️ Modifications à partager sous AGPL-3.0

### Usage Commercial
Pour intégration commerciale, SaaS, ou sans obligation de partage du code :

| Taille | Prix |
|--------|------|
| Petite entreprise (<10 employés) | 99€/an |
| Moyenne entreprise (10-50) | 499€/an |
| Grande entreprise (>50) | 1499€/an |

Contact : manugrolleau48@gmail.com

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

## Changelog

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
- Support multi-langues
- 8 thèmes couleurs
- Cache images

## Support

- **Issues** : [GitHub Issues](https://github.com/Kiriiaq/AutoBook/issues)
- **Email** : manugrolleau48@gmail.com
- **Donation** : [![Ko-fi](https://img.shields.io/badge/Ko--fi-Soutenir-ff5e5b?logo=ko-fi)](https://ko-fi.com/kiriiaq)

---

**Requis** : Python 3.11+ | **Dépendances** : reportlab, Pillow, customtkinter, tqdm
