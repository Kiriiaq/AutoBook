#!/usr/bin/env python3
"""Genere test/matrice_tests.xlsx (103 tests + feuille Synthese).

Ce script est execute UNE FOIS pour produire la matrice ; il n'a pas
besoin d'etre rejoue sauf si on veut regenerer une matrice vierge.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


HEADER_FILL = PatternFill("solid", fgColor="1E293B")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
CAT_FILLS = {
    "IHM":         PatternFill("solid", fgColor="DBEAFE"),
    "Paramètres":  PatternFill("solid", fgColor="DCFCE7"),
    "Entrées":     PatternFill("solid", fgColor="FEF3C7"),
    "Sorties":     PatternFill("solid", fgColor="EDE9FE"),
    "Cas limites": PatternFill("solid", fgColor="FECACA"),
    "Performance": PatternFill("solid", fgColor="E0F2FE"),
    "Robustesse":  PatternFill("solid", fgColor="FFE4E6"),
    "Régression":  PatternFill("solid", fgColor="FED7AA"),
}
BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)

COLUMNS = [
    ("ID_Test",          10),
    ("Catégorie",        14),
    ("Exigence liée",    14),
    ("Fonctionnalité",   28),
    ("Description",      60),
    ("Pré-requis",       30),
    ("Données entrée",   28),
    ("Résultat attendu", 60),
    ("Résultat obtenu",  40),
    ("Statut",           10),
    ("Sévérité",         12),
    ("Testeur",          14),
    ("Date",             12),
    ("Commentaires",     40),
]

# (ID, Categorie, REQ, Fonctionnalite, Description, Pre-requis, Donnees, Attendu, Severite)
TESTS = [
    # ============== T-001 .. T-020 — IHM widgets elementaires ===============
    ("T-001", "IHM", "REQ-007", "ModeToggle",
     "Bascule Debutant -> Avance via clic sur le bouton 'Avance'.",
     "AutoBook lance, mode courant = Debutant.",
     "Clic sur 'Avance' dans le header.",
     "Bouton Avance devient bleu, toast info affiche, ~/.autobook/ui_mode.json contient 'advanced'.",
     "Majeur"),
    ("T-002", "IHM", "REQ-007", "ModeToggle",
     "Bascule Avance -> Expert.",
     "Mode courant = Avance.", "Clic sur 'Expert'.",
     "Bouton Expert actif, mode persiste apres redemarrage.",
     "Mineur"),
    ("T-003", "IHM", "REQ-001", "Bouton Parcourir source",
     "Ouverture du dialog de selection de dossier source Polarsteps.",
     "AutoBook lance.", "Clic sur 'Parcourir' a cote de 'Dossier Polarsteps'.",
     "Dialog askdirectory ouvert ; selection met a jour l'Entry et logue.",
     "Bloquant"),
    ("T-004", "IHM", "REQ-002", "Bouton Parcourir sortie",
     "Ouverture du dialog de sauvegarde du PDF.",
     "AutoBook lance.", "Clic sur 'Parcourir' a cote de 'Fichier PDF'.",
     "Dialog asksaveasfilename ; extension .pdf imposee ; Entry mise a jour.",
     "Bloquant"),
    ("T-005", "IHM", "REQ-001", "Bouton Parcourir cover",
     "Selection image de couverture.",
     "AutoBook lance.", "Clic sur 'Parcourir' couverture.",
     "Dialog askopenfilename filtre images ; Entry mise a jour.",
     "Mineur"),
    ("T-006", "IHM", "—", "Slider Photos/page",
     "Glisser le slider 'Photos/page' de 1 a 9.",
     "Carte 'Mise en page' visible.", "Glisser de gauche a droite.",
     "Label numerique se met a jour en temps reel ; valeur entiere.",
     "Mineur"),
    ("T-007", "IHM", "—", "Slider Marge",
     "Glisser le slider 'Marge' de 5 a 50 mm.",
     "Carte 'Mise en page'.", "Glisser le slider.",
     "Label 'Xmm (Ypx)' mis a jour ; conversion mm->px coherente (72 DPI).",
     "Mineur"),
    ("T-008", "IHM", "—", "OptionCardGroup Format",
     "Selection d'un format papier via les cartes-vignettes.",
     "Carte 'Mise en page'.", "Clic sur la carte A3.",
     "Bordure accent + icone check visible sur A3 ; preview pane se rafraichit ~300 ms apres.",
     "Majeur"),
    ("T-009", "IHM", "—", "Switch Paysage",
     "Bascule orientation portrait/paysage.",
     "Carte 'Mise en page'.", "Toggle du switch.",
     "Preview se rafraichit, dimensions PDF inversees au prochain rendu.",
     "Majeur"),
    ("T-010", "IHM", "—", "Reset Mise en page",
     "Bouton reset (↺) en haut de la carte.",
     "Au moins 2 parametres modifies dans la carte.", "Clic sur ↺.",
     "Valeurs revenues aux defauts (A4, paysage, 2 photos/page, marge 20, espacement 8).",
     "Mineur"),
    ("T-011", "IHM", "—", "Collapse carte Style des photos",
     "Repliage/depliage d'une carte collapsible.",
     "Carte 'Style des photos' visible.", "Clic sur le titre ou l'icone ▼.",
     "Contenu masque puis ré-affiche au prochain clic.",
     "Mineur"),
    ("T-012", "IHM", "—", "Tooltip checkbox Couverture",
     "Tooltip au survol d'une checkbox.",
     "Carte 'Options photos'.", "Survol 250 ms sur 'Inclure couverture'.",
     "Infobulle affichee ; disparait au quit.",
     "Cosmétique"),
    ("T-013", "IHM", "—", "Toasts",
     "Toast de creation de projet.",
     "AutoBook lance.", "Creation d'un nouveau projet.",
     "Toast vert 'Projet X cree' visible 3 s, fade-out.",
     "Mineur"),
    ("T-014", "IHM", "—", "PreviewPane onglets",
     "Bascule entre les 3 onglets de l'apercu.",
     "PreviewPane visible.", "Clic sur 'Page interieure'.",
     "Onglet bleu actif ; canvas redessine ; label page mis a jour.",
     "Majeur"),
    ("T-015", "IHM", "—", "PreviewPane navigation",
     "Boutons ‹ et › pour changer de page.",
     "PDF apercu charge.", "Clic sur ›.",
     "Page suivante affichee, label 'Page X / N' incremente.",
     "Majeur"),
    ("T-016", "IHM", "REQ-008", "Raccourci Ctrl+1",
     "Raccourci global pour mode Debutant.",
     "AutoBook lance, focus non-input.", "Presser Ctrl+1.",
     "Mode toggle bascule sur Debutant ; toast affiche.",
     "Majeur"),
    ("T-017", "IHM", "REQ-008", "Raccourci Ctrl+2",
     "Raccourci global pour mode Avance.", "AutoBook lance.", "Ctrl+2.",
     "Mode toggle bascule sur Avance.", "Majeur"),
    ("T-018", "IHM", "REQ-008", "Raccourci Ctrl+3",
     "Raccourci global pour mode Expert.", "AutoBook lance.", "Ctrl+3.",
     "Mode toggle bascule sur Expert.", "Majeur"),
    ("T-019", "IHM", "REQ-008", "Raccourci Ctrl+4",
     "Focus colonne parametres.", "AutoBook lance.", "Ctrl+4.",
     "Focus tab dans main_container ; toast info 'Focus : panneau parametres'.",
     "Majeur"),
    ("T-020", "IHM", "REQ-008", "Raccourci Ctrl+5",
     "Focus panneau apercu.", "AutoBook lance.", "Ctrl+5.",
     "Focus tab dans preview_pane ; toast 'Focus : panneau apercu'.",
     "Majeur"),
    # ============== T-021 .. T-030 — IHM Bibliotheque ==============
    ("T-021", "IHM", "REQ-004", "Bouton + Nouveau projet",
     "Creation d'un projet via le bouton de la bibliotheque.",
     "AutoBook lance.", "Clic '+ Nouveau projet' puis selection d'un dossier.",
     "Dialog askdirectory ouvre ; toast vert ; nouvelle ligne dans la bibliotheque ; current_id mis a jour.",
     "Bloquant"),
    ("T-022", "IHM", "REQ-004", "Sauver projet courant",
     "Sauvegarde du projet courant avec les settings actuels.",
     "Un projet existe et est selectionne.", "Modifier 2 settings, clic 'Sauver projet courant'.",
     "Projet mis a jour dans ~/.autobook/projects.json ; updated_at change ; refresh panneau.",
     "Majeur"),
    ("T-023", "IHM", "REQ-005", "Bouton Generer tous",
     "Lancement batch sur les projets prets.",
     "Bibliotheque avec >=2 projets prets.", "Clic 'Generer tous'.",
     "Confirmation messagebox ; demarrage batch sequentiel ; barre de progression deterministe.",
     "Bloquant"),
    ("T-024", "IHM", "REQ-023", "Bouton Vider la bibliotheque",
     "Suppression de tous les projets avec confirmation (Lot B).",
     "Bibliotheque avec >=3 projets.", "Clic 'Vider la bibliotheque'.",
     "Modal warning 'Supprimer n projets ?' ; OK -> tous supprimes ; refresh ; subtitle '0 projet'.",
     "Majeur"),
    ("T-025", "IHM", "REQ-004", "Bouton Renommer",
     "Renommage d'un projet via popup.",
     "1 projet existant.", "Clic 'Renommer', saisir 'Nouveau Nom', Entree.",
     "Popup ferme ; nom de la ligne mis a jour ; persistance disque.",
     "Mineur"),
    ("T-026", "IHM", "REQ-004", "Bouton Dupliquer",
     "Duplication d'un projet.", "1 projet existant.", "Clic 'Dupliquer'.",
     "Nouvelle ligne avec ' (copie)' suffixee ; status reset a pending ; nouveau id.",
     "Mineur"),
    ("T-027", "IHM", "REQ-022", "Bouton Supprimer",
     "Confirmation suppression projet (Lot B).",
     "1 projet existant.", "Clic 'Supprimer', refuser modal.",
     "Refus -> projet conserve ; acceptation -> projet retire et current_id reaffecte si besoin.",
     "Bloquant"),
    ("T-028", "IHM", "REQ-008", "Raccourci Ctrl+N",
     "Nouveau projet par raccourci.",
     "AutoBook lance.", "Ctrl+N.",
     "Dialog dossier ouvre ; selection -> projet cree et ajoute a la bibliotheque.",
     "Majeur"),
    ("T-029", "IHM", "REQ-008", "Raccourci Ctrl+S",
     "Sauvegarde config par raccourci.", "AutoBook lance.", "Ctrl+S.",
     "Settings sauvegardes ; messagebox 'Configuration sauvegardee'.",
     "Majeur"),
    ("T-030", "IHM", "REQ-004", "QuickDropZone clic",
     "Visibilite et fonctionnement de la zone d'ajout rapide.",
     "Bibliotheque non vide.", "Clic sur le bandeau bleu sous le header.",
     "Dialog dossier ; selection -> projet cree avec la config courante reutilisee + toast.",
     "Majeur"),
    # ============== T-031 .. T-045 — Parametres pairwise et avances ==============
    ("T-031", "Paramètres", "REQ-003", "Combinaison A4 portrait 2pp Voyage Classique Débutant",
     "Generation PDF combinaison pairwise #1.",
     "Source input_nominal.", "Configurer puis Generer.",
     "PDF produit, mode = Debutant, format A4 portrait, 2 photos/page, theme Classique, template Voyage.",
     "Majeur"),
    ("T-032", "Paramètres", "REQ-003", "A4 paysage 4pp Famille Marine Avancé",
     "Combinaison pairwise #2.",
     "Source input_nominal.", "Configurer puis Generer.",
     "PDF produit, A4 paysage, 4 photos/page, Famille/Marine, mode Avance.",
     "Majeur"),
    ("T-033", "Paramètres", "REQ-003", "A3 portrait 1pp Classique Forêt Expert",
     "Combinaison pairwise #3.",
     "Source input_nominal.", "Configurer puis Generer.",
     "PDF produit, A3 portrait, 1 photo/page, Classique/Foret, mode Expert.",
     "Majeur"),
    ("T-034", "Paramètres", "REQ-003", "A3 paysage 9pp Moderne Sunset Débutant",
     "Combinaison pairwise #4.",
     "Source input_nominal.", "Configurer puis Generer.",
     "PDF produit, A3 paysage, 9 photos/page, Moderne/Sunset.",
     "Majeur"),
    ("T-035", "Paramètres", "REQ-003", "A5 portrait 4pp Voyage Forêt Avancé",
     "Combinaison pairwise #5.",
     "Source input_nominal.", "Configurer puis Generer.",
     "PDF produit, A5 portrait, 4 photos/page.",
     "Majeur"),
    ("T-036", "Paramètres", "REQ-003", "A5 paysage 1pp Famille Sunset Expert",
     "Combinaison pairwise #6.",
     "Source input_nominal.", "Configurer puis Generer.",
     "PDF produit, A5 paysage, 1 photo/page.",
     "Majeur"),
    ("T-037", "Paramètres", "REQ-003", "Letter portrait 9pp Classique Marine Débutant",
     "Combinaison pairwise #7.",
     "Source input_nominal.", "Configurer puis Generer.",
     "PDF produit, Letter portrait, 9 photos/page.",
     "Majeur"),
    ("T-038", "Paramètres", "REQ-003", "Letter paysage 2pp Moderne Classique Avancé",
     "Combinaison pairwise #8.",
     "Source input_nominal.", "Configurer puis Generer.",
     "PDF produit, Letter paysage, 2 photos/page.",
     "Majeur"),
    ("T-039", "Paramètres", "REQ-003", "Legal portrait 4pp Voyage Classique Expert",
     "Combinaison pairwise #9.",
     "Source input_nominal.", "Configurer puis Generer.",
     "PDF produit, Legal portrait, 4 photos/page.",
     "Mineur"),
    ("T-040", "Paramètres", "REQ-003", "Legal paysage 1pp Famille Marine Débutant",
     "Combinaison pairwise #10.",
     "Source input_nominal.", "Configurer puis Generer.",
     "PDF produit, Legal paysage, 1 photo/page.",
     "Mineur"),
    ("T-041", "Paramètres", "REQ-016", "Typographie tailles extremes",
     "Titre 48 / sous-titre 24 / corps 14 / legende 12.",
     "Source input_nominal.", "Configurer sliders puis Generer.",
     "PDF lisible, tailles respectees, pas de chevauchement.",
     "Mineur"),
    ("T-042", "Paramètres", "REQ-017", "Filigrane texte personnalise",
     "Filigrane '© AutoBook 2026', opacite 60 %, taille 48.",
     "Source input_nominal.", "Configurer filigrane puis Generer.",
     "Texte filigrane visible en transparence sur chaque page (sauf cover).",
     "Mineur"),
    ("T-043", "Paramètres", "REQ-018", "Style photos avance",
     "Bordure 5 px noire + ombre portee + rayon 15 px.",
     "Source input_nominal.", "Configurer style puis Generer.",
     "Photos avec coins arrondis, bordure et ombre visibles.",
     "Mineur"),
    ("T-044", "Paramètres", "REQ-025", "Pro print combine",
     "Reperes de coupe + fond perdu + mode livre.",
     "Source input_nominal.", "Cocher 3 options puis Generer.",
     "PDF avec marques de coupe aux 4 coins, fond perdu et marges alternees.",
     "Majeur"),
    ("T-045", "Paramètres", "REQ-029", "Titres automatiques",
     "Activation generation titres depuis noms de dossiers.",
     "Source avec dossiers nommes '2024_03_15_Paris'.",
     "Activer + template '{Lieu} — {Date}' puis Generer.",
     "Titres de sections = 'Paris — 15 Mars 2024' au lieu des metadata.",
     "Majeur"),
    # ============== T-046 .. T-060 — Entrees ==============
    ("T-046", "Entrées", "REQ-001", "input_nominal",
     "Cas de reference : trip.json 10 etapes, 50 photos JPG.",
     "test/inputs/input_nominal/ pret.", "Lancer Generer dessus.",
     "PDF complet genere sans erreur, ~30 pages.",
     "Bloquant"),
    ("T-047", "Entrées", "REQ-012", "input_vide",
     "Dossier sans trip.json.",
     "Dossier 'input_vide/' contient juste un .gitkeep.", "Selectionner et Generer.",
     "Messagebox warning 'trip.json est introuvable' ; pas de plantage.",
     "Majeur"),
    ("T-048", "Entrées", "REQ-012", "input_trip_vide",
     "trip.json structurellement valide mais quasi vide.",
     "trip.json = {'name': '', 'all_steps': []}.", "Selectionner et Generer.",
     "PDF cover seulement ou message clair 'aucune etape'.",
     "Majeur"),
    ("T-049", "Entrées", "REQ-012", "input_trip_malforme",
     "trip.json JSON invalide.",
     "Fichier '{name: broken,'.", "Generer.",
     "Erreur JSONDecodeError attrapee, messagebox erreur lisible.",
     "Majeur"),
    ("T-050", "Entrées", "REQ-012", "input_trip_zero_steps",
     "trip.json valide avec all_steps=[].", "trip.json valide.", "Generer.",
     "PDF cover + 'Aucune etape' OU message d'avertissement.",
     "Majeur"),
    ("T-051", "Entrées", "REQ-003", "input_photos_manquantes (skip)",
     "trip.json reference 10 photos, 5 manquent.",
     "skip_missing_photos = True.", "Generer.",
     "PDF avec 5 photos seulement, log warnings, pas de plantage.",
     "Majeur"),
    ("T-052", "Entrées", "REQ-003", "input_photos_manquantes (no skip)",
     "Meme dossier que T-051.",
     "skip_missing_photos = False.", "Generer.",
     "Placeholder image OU erreur claire pour chaque photo manquante.",
     "Majeur"),
    ("T-053", "Entrées", "REQ-003", "input_volumineux",
     "200 etapes x 5 photos = 1000 photos.",
     "Dossier genere automatiquement.", "Generer A4 4pp.",
     "PDF produit en < 5 min, ~250 pages, RAM stable < 1 Go.",
     "Majeur"),
    ("T-054", "Entrées", "REQ-019", "input_caracteres_speciaux",
     "Titres avec é, à, °, μ, Ω, emoji 🌴.",
     "trip.json en UTF-8.", "Generer.",
     "Caracteres rendus correctement dans le PDF ; pas d'encodage casse.",
     "Majeur"),
    ("T-055", "Entrées", "REQ-019", "input_japonais",
     "Titres en kanji + katakana.",
     "Polices NotoSansJP installees.", "Generer.",
     "Caracteres japonais affiches correctement (pas de carre tofu).",
     "Mineur"),
    ("T-056", "Entrées", "REQ-019", "input_thai",
     "Titres en thai.", "Polices NotoSansThai installees.", "Generer.",
     "Caracteres thai affiches correctement.", "Mineur"),
    ("T-057", "Entrées", "REQ-019", "input_arabe",
     "Titres en arabe (RTL).",
     "Polices NotoSansArabic (si presentes).", "Generer.",
     "Texte rendu (direction droite-a-gauche au mieux selon ReportLab).",
     "Mineur"),
    ("T-058", "Entrées", "REQ-003", "input_photos_raw",
     "1 NEF + 1 CR2 + 1 DNG.",
     "rawpy + imageio installes.", "Generer.",
     "Photos RAW converties via rawpy.imread + imageio.imwrite, rendues dans le PDF.",
     "Majeur"),
    ("T-059", "Entrées", "REQ-003", "input_photos_heic",
     "Photos HEIC (Apple).", "pillow_heif installe.", "Generer.",
     "Photos HEIC lues via register_heif_opener et rendues dans le PDF.",
     "Majeur"),
    ("T-060", "Entrées", "REQ-003", "input_chemin_avec_espaces",
     "Dossier 'Mon voyage 2026 — île' (espaces + accents).",
     "Dossier renomme.", "Selectionner et Generer.",
     "Generation OK, log sans erreur d'encodage Windows.",
     "Majeur"),
    # ============== T-061 .. T-075 — Sorties ==============
    ("T-061", "Sorties", "REQ-003", "Validite PDF (page 1)",
     "Page 1 du PDF = couverture.", "Source input_nominal.", "Generer puis ouvrir PDF.",
     "Premiere page contient titre du voyage + image cover.",
     "Bloquant"),
    ("T-062", "Sorties", "REQ-003", "Nombre de pages",
     "N = ⌈ photos / pp ⌉ + cover + separateurs eventuels.",
     "Source input_nominal (50 photos, 2pp, cover+1).", "Generer.",
     "PDF a 26 pages (50/2 + 1).", "Bloquant"),
    ("T-063", "Sorties", "REQ-014", "Template Voyage",
     "Application du template Voyage.",
     "Source input_nominal.", "Choisir template Voyage + Generer.",
     "Couleurs primaires PDF = palette Voyage.", "Majeur"),
    ("T-064", "Sorties", "REQ-015", "Theme Marine",
     "Application du theme Marine.",
     "Source input_nominal.", "Choisir theme Marine + Generer.",
     "Couleurs principales PDF = palette marine (bleus).", "Majeur"),
    ("T-065", "Sorties", "REQ-017", "Filigrane visible",
     "Filigrane present sur chaque page sauf cover.",
     "Filigrane configure 'CONFIDENTIEL'.", "Generer.",
     "Texte 'CONFIDENTIEL' transparent visible sur p.2..N.",
     "Majeur"),
    ("T-066", "Sorties", "REQ-025", "Reperes de coupe",
     "Marques de coupe aux 4 coins du PDF.",
     "crop_marks=True.", "Generer.",
     "Pages avec 4 marques en croix aux coins, ~5 mm de chaque bord.",
     "Majeur"),
    ("T-067", "Sorties", "REQ-026", "Mode livre",
     "Marges alternees pour reliure.", "book_mode=True.", "Generer.",
     "Pages impaires : marge interieure plus grande ; pages paires : inverse.",
     "Majeur"),
    ("T-068", "Sorties", "REQ-027", "Mosaique intelligente",
     "Disposition adaptee a l'orientation des photos.",
     "Source avec mix portrait/paysage.", "smart_mosaic=True + Generer.",
     "Photos paysage regroupees, portraits regroupes ; pas de melange chaotique.",
     "Majeur"),
    ("T-069", "Sorties", "REQ-028", "Photos pleine page",
     "Photos panoramiques affichees en pleine page.",
     "full_page_photos=True + source avec photos panoramiques.", "Generer.",
     "Photos avec ratio >2:1 affichees en pleine page sans bordure.",
     "Mineur"),
    ("T-070", "Sorties", "REQ-029", "Titres automatiques",
     "Verification du contenu des titres generes.",
     "Source avec dossier '2024_03_15_Paris'.", "auto_titles=True + Generer.",
     "Titres = 'Paris — 15 Mars 2024' dans la TOC et l'en-tete de section.",
     "Mineur"),
    ("T-071", "Sorties", "REQ-019", "Polices CJK",
     "Caracteres japonais dans le PDF.",
     "Source input_japonais.", "Generer.",
     "Caracteres lisibles, pas de tofu, glyphes Noto JP.",
     "Majeur"),
    ("T-072", "Sorties", "REQ-019", "Polices Thai",
     "Caracteres thai dans le PDF.",
     "Source input_thai.", "Generer.",
     "Caracteres lisibles, glyphes Noto Thai.",
     "Mineur"),
    ("T-073", "Sorties", "REQ-013", "Persistance settings",
     "Settings restaures apres redemarrage.",
     "Modifier 5 settings + Sauver config.", "Quitter et relancer.",
     "Settings rechargees, valeurs identiques.",
     "Majeur"),
    ("T-074", "Sorties", "REQ-013", "Persistance bibliotheque",
     "Projets restaures apres redemarrage.",
     "3 projets crees.", "Quitter et relancer.",
     "3 projets rechargees, current_id correct.",
     "Majeur"),
    ("T-075", "Sorties", "—", "Apercu rapide",
     "Generation PDF temporaire 2 etapes max.",
     "Source input_nominal.", "Clic 'Apercu rapide'.",
     "PDF preview_temp.pdf cree, ouvert dans visionneuse OS, 2 etapes max.",
     "Majeur"),
    # ============== T-076 .. T-085 — Cas limites ==============
    ("T-076", "Cas limites", "REQ-024", "Generer sans source",
     "Bouton P0 desactive sans source (Lot D).",
     "AutoBook lance, input_folder vide.", "Observer le bouton.",
     "'Generer mon album' en state=disabled, opacite reduite.",
     "Bloquant"),
    ("T-077", "Cas limites", "REQ-024", "Generer sans output",
     "Bouton P0 desactive sans output.",
     "Source selectionnee mais output vide.", "Observer.",
     "Bouton en state=disabled.",
     "Majeur"),
    ("T-078", "Cas limites", "REQ-024", "Source sans trip.json",
     "Bouton P0 desactive si trip.json absent.",
     "Dossier vide selectionne.", "Observer.",
     "Bouton grise (verification (input_folder/trip.json).exists()).",
     "Majeur"),
    ("T-079", "Cas limites", "REQ-011", "Progress bar etat initial",
     "Barre visible avec label '0 %' au lancement.",
     "AutoBook lance.", "Observer le footer.",
     "Barre de progression hauteur 16 px, fond gris, label '0 %' a droite.",
     "Majeur"),
    ("T-080", "Cas limites", "REQ-009", "Generer tous bibliotheque vide",
     "Comportement si aucun projet pret.",
     "Bibliotheque vide.", "Clic 'Generer tous'.",
     "Messagebox info 'Aucun projet ne peut etre genere'.",
     "Mineur"),
    ("T-081", "Cas limites", "REQ-005", "Batch avec 1 projet KO",
     "1 projet sur 3 sans trip.json en mode batch.",
     "3 projets, 1 avec dossier vide.", "Generer tous.",
     "1 projet en error, 2 en done ; resume final 'Reussis : 2, Echecs : 1'.",
     "Majeur"),
    ("T-082", "Cas limites", "REQ-021", "Vider le cache",
     "Bouton 'Vider le cache' fonctionne.",
     "Carte Qualite et cache expandee.", "Clic 'Vider le cache'.",
     "Cache supprime, messagebox 'X fichiers supprimes'.",
     "Mineur"),
    ("T-083", "Cas limites", "REQ-012", "Output read-only",
     "Tentative d'ecriture sur fichier verrouille.",
     "PDF sortie ouvert dans un visionneur, lock OS.", "Generer.",
     "Erreur PermissionError attrapee, messagebox lisible.",
     "Majeur"),
    ("T-084", "Cas limites", "REQ-003", "trip.json 0 photo",
     "Voyage sans aucune photo.",
     "trip.json valide, all_steps avec steps sans photos.", "Generer.",
     "PDF cover + pages texte uniquement, pas de plantage.",
     "Mineur"),
    ("T-085", "Cas limites", "REQ-019", "Titre 500 caracteres",
     "Texte tres long dans titre etape.",
     "trip.json avec nom etape = 500 char.", "Generer.",
     "Wrap ou troncature propre dans le PDF, pas d'overflow.",
     "Mineur"),
    # ============== T-086 .. T-091 — Performance ==============
    ("T-086", "Performance", "—", "Demarrage app (script)",
     "Splash + main window < 10 s en mode script.",
     "python main.py.", "Chronometrer.",
     "AlbumMakerGUI affichee en moins de 10 s.",
     "Majeur"),
    ("T-087", "Performance", "REQ-030", "Demarrage EXE",
     "AutoBook.exe (onefile) demarre < 15 s (extraction MEIPASS).",
     "dist/AutoBook.exe present.", "Double-clic + chrono.",
     "Fenetre principale affichee en moins de 15 s.",
     "Majeur"),
    ("T-088", "Performance", "REQ-006", "Preview debounce",
     "Modifications rapides : 1 seul render apres 300 ms.",
     "Source nominale chargee.", "Glisser 5 sliders en 1 s.",
     "Une seule generation preview dans les 300 ms apres le dernier mouvement.",
     "Mineur"),
    ("T-089", "Performance", "REQ-003", "Generation 50 photos A4",
     "Generation sans cache < 30 s.",
     "Cache desactive.", "Generer input_nominal A4 2pp.",
     "PDF produit en moins de 30 s sur i7/16Go.",
     "Majeur"),
    ("T-090", "Performance", "REQ-021", "Generation avec cache",
     "Run 2 < 50 % du temps du Run 1.",
     "Cache active.", "Generer 2 fois la meme source.",
     "Temps Run 2 < 0.5 x Temps Run 1.",
     "Majeur"),
    ("T-091", "Performance", "REQ-005", "Batch 5 projets fuite memoire",
     "Generer tous sur 5 projets, monitor RAM.",
     "Bibliotheque de 5 projets identiques.", "Generer tous + monitor.",
     "Delta RAM entre 1er et 5e projet < 100 Mo.",
     "Majeur"),
    # ============== T-092 .. T-100 — Robustesse ==============
    ("T-092", "Robustesse", "REQ-010", "Double-clic Generer",
     "Protection double lancement (Lot D).",
     "Source valide.", "Double-clic rapide sur 'Generer mon album'.",
     "Un seul thread demarre ; bouton se grise apres le 1er clic.",
     "Majeur"),
    ("T-093", "Robustesse", "REQ-009", "Escape pendant single",
     "Touche Echap pendant generation simple.",
     "Generation en cours.", "Presser Echap.",
     "Toast warning ; generation courante se termine ; pas de nouveau lancement possible.",
     "Majeur"),
    ("T-094", "Robustesse", "REQ-009", "Escape pendant batch",
     "Echap pendant generation en lot.",
     "Generation tous sur 3+ projets en cours.", "Echap au 2e projet.",
     "Projet courant termine, autres ignores ; resume 'annulee, Reussis : 1, Ignores : 2'.",
     "Majeur"),
    ("T-095", "Robustesse", "REQ-009", "Bouton Annuler",
     "Bouton Annuler dans le footer (Lot D).",
     "Generation en cours.", "Clic bouton 'Annuler' rouge.",
     "Idem T-094.", "Majeur"),
    ("T-096", "Robustesse", "REQ-009", "Reset apres annulation",
     "App revient en etat stable apres annulation.",
     "Annulation effectuee.", "Verifier l'IHM.",
     "_busy=False, generate_btn re-active, progress_label='Pret', cancel_btn cache.",
     "Majeur"),
    ("T-097", "Robustesse", "—", "trip.json corrompu binaire",
     "Fichier binaire renomme trip.json.",
     "trip.json = .png renomme.", "Generer.",
     "UnicodeDecodeError ou JSONDecodeError attrape, messagebox claire.",
     "Majeur"),
    ("T-098", "Robustesse", "—", "Photo 0 byte",
     "Photo presente mais vide.",
     "Photo de 0 octet dans le dossier.", "Generer.",
     "Photo ignoree si skip_missing, sinon erreur PIL attrapee.",
     "Mineur"),
    ("T-099", "Robustesse", "—", "Fermer fenetre pendant gen",
     "Click sur X de la fenetre pendant generation.",
     "Generation en cours.", "Clic X.",
     "Thread daemon meurt avec le main, pas de processus zombie.",
     "Majeur"),
    ("T-100", "Robustesse", "REQ-020", "Wizard supprime si library non vide",
     "Wizard n'apparait pas si bibliotheque non vide (Lot B).",
     "Supprimer ~/.autobook/wizard_seen.", "Lancer AutoBook avec library non vide.",
     "Wizard NE s'ouvre PAS, _mark_wizard_seen() est appele.",
     "Mineur"),
    # ============== T-101 .. T-103 — Regression ==============
    ("T-101", "Régression", "REQ-008", "Bug Ctrl+1..5 historique",
     "Bug initial : raccourcis non fonctionnels (avant Lot A).",
     "Build post-Lot A.", "Tester Ctrl+1..5 dans differents contextes.",
     "Tous les raccourcis repondent, meme quand un Entry a le focus (return 'break').",
     "Bloquant"),
    ("T-102", "Régression", "REQ-011", "Bug barre progression (Lot C)",
     "Bug initial : barre invisible 6 px.",
     "Build post-Lot C.", "Observer le footer au lancement.",
     "Barre visible (hauteur 16 px), label '0 %' visible.",
     "Bloquant"),
    ("T-103", "Régression", "REQ-022", "Bug suppression sans confirm (Lot B)",
     "Bug initial : suppression instantanee.",
     "Build post-Lot B.", "Clic Supprimer sur un projet.",
     "Modal de confirmation obligatoire avant suppression.",
     "Bloquant"),
]


def build_workbook(output_path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Matrice"

    # Header
    for col_idx, (header, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"

    # Rows
    for row_idx, t in enumerate(TESTS, start=2):
        tid, cat, req, fonc, desc, prereq, donnees, attendu, severite = t
        values = [tid, cat, req, fonc, desc, prereq, donnees, attendu,
                  "", "", severite, "", "", ""]
        for col_idx, val in enumerate(values, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
            if col_idx == 2 and cat in CAT_FILLS:
                cell.fill = CAT_FILLS[cat]
        ws.row_dimensions[row_idx].height = 42

    # Data validation sur Statut
    from openpyxl.worksheet.datavalidation import DataValidation
    dv_statut = DataValidation(
        type="list", formula1='"OK,NOK,N/A,En cours,Bloqué"',
        allow_blank=True, showDropDown=False,
    )
    dv_statut.add(f"J2:J{len(TESTS) + 1}")
    ws.add_data_validation(dv_statut)

    dv_severite = DataValidation(
        type="list", formula1='"Bloquant,Majeur,Mineur,Cosmétique"',
        allow_blank=True, showDropDown=False,
    )
    dv_severite.add(f"K2:K{len(TESTS) + 1}")
    ws.add_data_validation(dv_severite)

    # Synthese sheet
    s = wb.create_sheet("Synthèse")
    s.column_dimensions["A"].width = 22
    s.column_dimensions["B"].width = 12
    s.column_dimensions["C"].width = 12
    s.column_dimensions["D"].width = 12
    s.column_dimensions["E"].width = 14
    s.column_dimensions["F"].width = 14
    s["A1"] = "QUALIFICATION AutoBook v2.2.0"
    s["A1"].font = Font(bold=True, size=14, color="1E293B")
    s["A2"] = "Synthese par categorie"
    s["A2"].font = Font(bold=True, size=11, color="475569")

    s["A4"] = "Categorie"
    s["B4"] = "Total"
    s["C4"] = "OK"
    s["D4"] = "NOK"
    s["E4"] = "N/A"
    s["F4"] = "Taux OK"
    for col in "ABCDEF":
        s[f"{col}4"].fill = HEADER_FILL
        s[f"{col}4"].font = HEADER_FONT
        s[f"{col}4"].alignment = Alignment(horizontal="center")
        s[f"{col}4"].border = BORDER

    categories = ["IHM", "Paramètres", "Entrées", "Sorties",
                  "Cas limites", "Performance", "Robustesse", "Régression"]
    for i, cat in enumerate(categories, start=5):
        s.cell(row=i, column=1, value=cat).fill = CAT_FILLS.get(cat, PatternFill())
        s.cell(row=i, column=1).font = Font(bold=True)
        s.cell(row=i, column=2, value=f'=COUNTIF(Matrice!B:B,"{cat}")')
        s.cell(row=i, column=3, value=f'=COUNTIFS(Matrice!B:B,"{cat}",Matrice!J:J,"OK")')
        s.cell(row=i, column=4, value=f'=COUNTIFS(Matrice!B:B,"{cat}",Matrice!J:J,"NOK")')
        s.cell(row=i, column=5, value=f'=COUNTIFS(Matrice!B:B,"{cat}",Matrice!J:J,"N/A")')
        s.cell(row=i, column=6, value=f'=IFERROR(C{i}/(B{i}-E{i}),0)')
        s.cell(row=i, column=6).number_format = "0.0%"
        for c in range(1, 7):
            s.cell(row=i, column=c).border = BORDER

    total_row = 5 + len(categories)
    s.cell(row=total_row, column=1, value="TOTAL").font = Font(bold=True, size=12)
    s.cell(row=total_row, column=1).fill = PatternFill("solid", fgColor="E5E7EB")
    for c, letter in enumerate("BCDE", start=2):
        s.cell(row=total_row, column=c, value=f"=SUM({letter}5:{letter}{total_row-1})").font = Font(bold=True)
        s.cell(row=total_row, column=c).fill = PatternFill("solid", fgColor="E5E7EB")
    s.cell(row=total_row, column=6,
           value=f"=IFERROR(C{total_row}/(B{total_row}-E{total_row}),0)").font = Font(bold=True)
    s.cell(row=total_row, column=6).number_format = "0.0%"
    s.cell(row=total_row, column=6).fill = PatternFill("solid", fgColor="E5E7EB")
    for c in range(1, 7):
        s.cell(row=total_row, column=c).border = BORDER

    # Severite
    s["A" + str(total_row + 2)] = "Synthese par severite"
    s["A" + str(total_row + 2)].font = Font(bold=True, size=11, color="475569")
    s.cell(row=total_row + 3, column=1, value="Severite")
    s.cell(row=total_row + 3, column=2, value="Total")
    s.cell(row=total_row + 3, column=3, value="OK")
    s.cell(row=total_row + 3, column=4, value="NOK")
    s.cell(row=total_row + 3, column=5, value="N/A")
    s.cell(row=total_row + 3, column=6, value="Taux OK")
    for c in range(1, 7):
        s.cell(row=total_row + 3, column=c).fill = HEADER_FILL
        s.cell(row=total_row + 3, column=c).font = HEADER_FONT
        s.cell(row=total_row + 3, column=c).alignment = Alignment(horizontal="center")
        s.cell(row=total_row + 3, column=c).border = BORDER

    severites = ["Bloquant", "Majeur", "Mineur", "Cosmétique"]
    for i, sev in enumerate(severites, start=total_row + 4):
        s.cell(row=i, column=1, value=sev).font = Font(bold=True)
        s.cell(row=i, column=2, value=f'=COUNTIF(Matrice!K:K,"{sev}")')
        s.cell(row=i, column=3, value=f'=COUNTIFS(Matrice!K:K,"{sev}",Matrice!J:J,"OK")')
        s.cell(row=i, column=4, value=f'=COUNTIFS(Matrice!K:K,"{sev}",Matrice!J:J,"NOK")')
        s.cell(row=i, column=5, value=f'=COUNTIFS(Matrice!K:K,"{sev}",Matrice!J:J,"N/A")')
        s.cell(row=i, column=6, value=f'=IFERROR(C{i}/(B{i}-E{i}),0)')
        s.cell(row=i, column=6).number_format = "0.0%"
        for c in range(1, 7):
            s.cell(row=i, column=c).border = BORDER

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    print(f"OK : {output_path}  ({len(TESTS)} tests, 2 feuilles)")


if __name__ == "__main__":
    test_dir = Path(__file__).resolve().parent.parent
    build_workbook(test_dir / "matrice_tests.xlsx")
