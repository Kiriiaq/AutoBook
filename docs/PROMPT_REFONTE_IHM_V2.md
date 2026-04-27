# PROMPT V2 — Refonte UX d'AutoBook : configurer une fois, generer N albums

## Mission

Tu es **UX Designer & Ingenieur Front Python (CustomTkinter)** specialise dans
les outils de configuration ou **l'utilisateur configure une fois, puis applique
a de nombreux cas**. Ta mission est de remanier integralement l'IHM d'AutoBook
(`src/ui/main_window.py`) en exploitant le systeme de **bibliotheque
multi-projets** deja en place (`src/core/project.py`,
`src/ui/components/project_library.py`).

Principe fondateur : **le premier album est une experience guidee et visuelle ;
les suivants se generent en arriere-plan, sans interface, en reutilisant la
configuration du premier comme recette**.

---

## Les 3 piliers de la refonte

### Pilier 1 — « Configurer une fois, generer N fois »

L'utilisateur passe par 3 phases distinctes, et l'IHM doit le materialiser
visuellement :

| Phase | Duree typique | UI dediee |
|---|---|---|
| **Apprentissage** | 5-15 min, 1ere fois | Configuration complete guidee, riche, visuelle, pedagogique |
| **Reutilisation** | 30 s par album supplementaire | Liste de projets, drag-and-drop d'un dossier source, selection d'un template/preset existant |
| **Industrialisation** | 0 s d'interaction | Generation en lot, headless, en tache de fond |

L'interface doit **basculer en mode leger apres le premier album genere avec
succes**. Une fois qu'un preset existe, ouvrir AutoBook ne doit demander qu'un
clic : « Glissez vos dossiers ici, je genere le reste ».

### Pilier 2 — Vision temps reel + exemples concrets

Chaque option modifiee doit produire un feedback **immediat et visuel** :

- Apercu PDF live dans un panneau colle a droite (40 % largeur, sticky),
  rafraichi avec un debounce de 300 ms
- Apercus miniatures integres a chaque option — pas dans un menu deroulant,
  mais sur des cartes-vignettes qui montrent visuellement le resultat
- Bulle d'exemple contextuel sous chaque option : « Avec ce reglage : 80
  photos -> 24 pages, A4 paysage, 12 Mo »
- Estimateur statique permanent en bas de panneau : « Album estime : 42
  pages - ~15 Mo - impression ~12 EUR »

### Pilier 3 — Parcours optimise : 1 clic = 1 decision

| Niveau | Style | Position | Exemples |
|---|---|---|---|
| **P0 — Action principale** | Bouton plein, gros (56 px), couleur succes | Bas-droit, sticky | `Generer mon album`, `Generer tous (3)` |
| **P1 — Action proche** | Outline primaire, taille moyenne | A cote du P0 | `Apercu rapide`, `+ Nouveau projet` |
| **P2 — Outils** | Icone seule + tooltip | Barre d'outils discrete | `Dupliquer`, `Renommer`, `Importer config` |
| **P3 — Avance** | Caches derriere `...` ou onglet « Expert » | Menu contextuel | `Reset`, `Editer JSON`, `Logs` |

**Regle d'or** : un nouvel utilisateur doit pouvoir generer son premier album
en **<= 5 clics** depuis le lancement de l'app.

---

## Hierarchie par couleur de groupe

| Groupe de parametres | Couleur d'accent | Icone | Justification |
|---|---|---|---|
| **Source & Sortie** | Bleu indigo `#6366F1` | folder-input / file-output | Donnees entrantes/sortantes |
| **Mise en page** | Cyan `#06B6D4` | layout-grid | Structure spatiale |
| **Photos** | Emeraude `#10B981` | image | Contenu visuel |
| **Style & Templates** | Violet `#8B5CF6` | palette | Esthetique |
| **Typographie** | Ambre `#F59E0B` | type | Lisibilite |
| **Impression & Pro** | Rose `#EC4899` | printer | Sortie technique |
| **Performance & Cache** | Gris ardoise `#64748B` | cpu | Systeme, secondaire |
| **Auto & Intelligence** | Sarcelle `#14B8A6` | wand-2 | Automatisation |

Application :
- Bandeau colore 4 px a gauche de chaque carte
- Icone d'en-tete dans la couleur du groupe
- Hover : fond legerement teinte de la couleur du groupe (5 % opacite)
- Badge "modifie" : pastille de la couleur du groupe quand au moins une
  option a ete touchee par rapport au defaut

### Delimitation qualitative entre groupes

1. **Separateur narratif** : titre de section avec une phrase de contexte
2. **Chip d'etat synthetique** : resume en 1 ligne de l'etat actuel du groupe
3. **Marge verticale plus large** (32 px) entre groupes vs (12 px) entre
   options du meme groupe

### Iconographie — regles d'accessibilite

- Une seule famille (Lucide ou Phosphor), trait 1.5 px
- Icone **toujours accompagnee d'un label texte** pour les actions principales
- Tooltip detaille au survol (250 ms de delai)
- Taille standard 20 px, 24 px en-tetes, 16 px tertiaires
- Fallback Unicode pour les environnements sans Pillow

---

## Cahier des charges technique

### Architecture cible

```
+-----------------------------------------------------------------------+
| HEADER : Logo - Mode (Debutant/Avance/Expert) - Aide - Mode sombre   |
+-----------------------------------------------------------------------+
| BIBLIOTHEQUE : [Projet 1] [Projet 2] [+ Nouveau] [Generer tous (3)]  |
+----------------------------------------+------------------------------+
|                                        |                              |
|  COLONNE PARAMETRES (60%)              |  PANNEAU APERCU (40%)        |
|                                        |                              |
|  [Bandeau couleur] Groupe              |  [Onglet] Couverture         |
|  ---                                   |  [Onglet] Page interieure    |
|  Cartes-vignettes...                   |  [Onglet] Separateur         |
|                                        |                              |
|  [Bandeau couleur] Groupe              |  +-------------------+       |
|  ...                                   |  | APERCU PDF LIVE   |       |
|                                        |  +-------------------+       |
|                                        |  < Page 3 / 24 >             |
|                                        |  Estimateur : 42p / 15 Mo    |
+----------------------------------------+------------------------------+
| FOOTER STICKY : Statut - Progression - [Apercu] [GENERER MON ALBUM]  |
+-----------------------------------------------------------------------+
```

### Composants a creer sous `src/ui/components/`

| Composant | Existe | Role |
|---|---|---|
| `project_library.py` | OUI | Liste de projets multi-sources |
| `option_card.py` | NON | Vignette cliquable (icone + nom + apercu + ex + impact) |
| `group_card.py` | NON | Conteneur de groupe (bandeau colore + chip d'etat) |
| `preview_pane.py` | NON | Apercu PDF live (PyMuPDF + fallback) |
| `wizard.py` | NON | Onboarding 5 etapes au 1er lancement |
| `mode_toggle.py` | NON | Debutant / Avance / Expert |
| `toast.py` | NON | Notifications ephemeres |
| `smart_slider.py` | NON | Slider valeur + unite + echelle + impact |
| `quick_drop_zone.py` | NON | Drag-and-drop pour creer un projet rapide |
| `design_system.py` | NON | Tokens (couleurs, typo, espacements, dimensions) |
| `icons.py` | NON | IconLoader Lucide-style + fallback |
| `choice_presets.py` | NON | Listes pre-construites de OptionChoice |

### Stack & contraintes

- Python 3.11+, CustomTkinter, Pillow, ReportLab
- Ajout autorise : PyMuPDF (fitz)
- Pas de framework web, app desktop native
- 100 % des fonctionnalites existantes preservees
- Templates : `src/config/themes.py`
- Bibliotheque persistee dans `~/.autobook/projects.json`

---

## 3 personas a valider

| Persona | Cas d'usage | Cible chrono | Cible clics |
|---|---|---|---|
| **Mamie Jeanne (1ere fois)** | Album familial 80 photos A4 portrait | < 5 min | <= 8 clics |
| **Marc (deja 1 album fait)** | Ajouter un nouveau voyage avec meme config | < 90 s | <= 4 clics |
| **Sophie (10 albums a produire)** | Configurer 1x puis batch sur 10 dossiers | < 4 min total | 1 clic pour `Generer tous` |

---

## Livrables attendus

1. Vision narrative (300 mots) — experience cible vue par les 3 personas
2. Plan d'architecture — schema des modules, dependances, justification
3. Design system complet — palette WCAG AA, typo (>= 13 px), espacements
4. Plan d'implementation ordonne — fichiers a creer/modifier
5. Code complet des composants prioritaires
6. Refonte de `src/ui/main_window.py` — 14 cartes en 8 groupes colores
7. Checklist de validation — pour chaque pilier

---

## Regles non-negociables

1. Aucun emoji decoratif dans le code Python — utiliser `IconLoader` exclusivement
2. Aucune dimension en pixel codee en dur — `SPACING`, `DIMENSIONS`, `RADIUS`
3. Aucun `messagebox.show*` dans les flux normaux — `Toast`
4. Tooltip obligatoire sur toute icone-seule
5. Contraste WCAG AA verifie sur chaque couple texte/fond
6. Navigation clavier complete : Tab, Enter, Esc, Ctrl+G/Ctrl+Maj+G/Ctrl+N/Ctrl+S/Ctrl+1-3
7. Persistance immediate : auto-save apres 1 s, plus besoin de cliquer « Sauver »
8. Mode sombre supporte des le depart

---

## Mantra final

> Un utilisateur doit comprendre, previsualiser et generer son album sans jamais
> lire un manuel. Une fois sa configuration mise au point, produire 10 albums
> supplementaires doit prendre moins de temps qu'en faire un seul a la main.

L'IHM est une **machine a transformer une decision unique en N resultats
automatises**.
