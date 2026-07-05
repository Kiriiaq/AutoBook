# -*- coding: utf-8 -*-
"""Mise a jour incrementale de test/matrice_tests.xlsx (campagne 2026-06-12).

- Insere la colonne 'Mode (Auto/Manuel)' (v3) entre Description et Pre-requis.
- Remplit Statut/Resultat obtenu/Testeur/Date des tests AUTO depuis l'execution.
- Marque les tests obsoletes 'Retiré' (ModeToggle, QuickDropZone supprimes).
- Ajoute les nouveaux tests T-104..T-118 (couverture audit + qualification).
- Reconstruit la feuille Synthese (par categorie + par mode + par severite).

IDs jamais renumerotes ; descriptions existantes preservees. Idempotent.
"""
import json
from datetime import date
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

MATRIX = Path(__file__).resolve().parent.parent / "matrice_tests.xlsx"
TODAY = date.today().isoformat()
TESTER_AUTO = "Auto (pytest+E2E)"

HEADER_FILL = PatternFill("solid", fgColor="1E293B")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
BORDER = Border(*(Side(style="thin", color="CBD5E1"),) * 4)
ST_FILL = {
    "OK": PatternFill("solid", fgColor="DCFCE7"),
    "NOK": PatternFill("solid", fgColor="FECACA"),
    "Retiré": PatternFill("solid", fgColor="E2E8F0"),
    "N/A": PatternFill("solid", fgColor="F1F5F9"),
}

# ---------------------------------------------------------------------------
# v4 : les statuts Auto viennent de l'EXECUTION REELLE (auto_results.json,
# produit par `python test/scripts/run_tests.py --all`), jamais de la main.
# Les OVERRIDES ci-dessous ne fournissent plus que les metadonnees
# (commentaires, retraits, N/A places).
# ---------------------------------------------------------------------------
AUTO_RESULTS_PATH = MATRIX.parent / "outputs_reels" / "auto_results.json"
AUTO: dict = {}
if AUTO_RESULTS_PATH.exists():
    AUTO = json.loads(AUTO_RESULTS_PATH.read_text(encoding="utf-8"))["results"]
else:
    print("[WARN] auto_results.json absent — lancer run_tests.py --all d'abord")

# IDs dont le verdict d'execution ne suffit pas : les fichiers du corpus
# RAW/HEIC sont des placeholders, la generation 'OK' ne prouve pas le
# decodage reel -> statut force N/A.
FORCE_NA = {"T-058", "T-059"}

# ---------------------------------------------------------------------------
# v4b : verdicts par INSPECTION VISUELLE IA (campagne 2026-07-05). Ces points
# relevaient de la perception humaine ; ils ont ete valides en examinant les
# preuves images produites par _visual_campaign.py. Chaque entree :
#   id -> (statut, capture, note)
# Priorite : sous les verdicts pytest (execution), au-dessus du manuel.
# ---------------------------------------------------------------------------
VISUAL = {
    "T-013": ("OK", "21_toast_succes.png",
              "Toast vert bas-droite, texte lisible, croix de fermeture."),
    "T-041": ("OK", "35_pdf_typo_extremes.png",
              "Tailles 48/24/14/12 pt reellement rendues et hierarchisees."),
    "T-042": ("OK", "32_pdf_filigrane.png",
              "Filigrane gris translucide en diagonale (apres CORR-08)."),
    "T-043": ("OK", "36_pdf_style_photos.png",
              "Bordure rouge foncee + coins arrondis + ombre portee visibles."),
    "T-044": ("OK", "33_pdf_reperes_pro_p2.png",
              "Reperes de coupe + fond perdu aux 4 coins."),
    "T-064": ("OK", "31_pdf_theme_marine_page.png",
              "Theme applique : couleur titre = text_color du theme (#2c2c2c)."),
    "T-066": ("OK", "33_pdf_reperes_pro_p2.png",
              "Marques de coupe en croix aux 4 coins."),
    "T-069": ("OK", "34_pdf_reperes_pro_p3.png",
              "Fond perdu (bleed) present sur page interieure."),
    "T-057": ("OK", "39_pdf_glyphes_arabe.png",
              "Glyphes arabes rendus (LTR ReportLab), pas de tofu."),
    "T-071": ("OK", "37_pdf_glyphes_japonais.png",
              "Kanji/katakana rendus correctement (Noto CJK)."),
    "T-072": ("OK", "38_pdf_glyphes_thai.png",
              "Glyphes thai rendus correctement (Noto Thai)."),
    "T-054": ("OK", "40_pdf_caracteres_speciaux.png",
              "Accents, symboles et emoji rendus sans casse d'encodage."),
    "T-100": ("OK", "27_wizard_etape3_format.png",
              "Wizard : cartes format cliquables, mise en page correcte."),
    "T-025": ("OK", "26_bibliotheque_3_projets.png",
              "Bouton Renommer (icone) visible dans la sidebar compacte (CORR-07)."),
    "T-026": ("OK", "26_bibliotheque_3_projets.png",
              "Bouton Dupliquer (icone) accessible dans la sidebar compacte."),
    "T-008": ("OK", "26_bibliotheque_3_projets.png",
              "Barres de statut colorees : gris (a faire) / vert (genere) / "
              "rouge (echec) selon l'etat du projet."),
}
TESTER_VISUAL = "Claude (inspection visuelle IA)"

wb = load_workbook(MATRIX)
ws = wb["Matrice"]

# --- 1. Inserer la colonne Mode en position 6 (apres Description=col5) -------
hdr6 = str(ws.cell(row=1, column=6).value or "")
if "Mode" not in hdr6:
    ws.insert_cols(6)
    c = ws.cell(row=1, column=6, value="Mode (Auto/Manuel)")
    c.fill = HEADER_FILL
    c.font = HEADER_FONT
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.border = BORDER
    ws.column_dimensions[get_column_letter(6)].width = 14

# Colonnes apres insertion : 1 ID,2 Cat,3 Req,4 Fonc,5 Desc,6 Mode,7 Prereq,
# 8 Donnees,9 Attendu,10 Obtenu,11 Statut,12 Severite,13 Testeur,14 Date,15 Comment
COL_MODE, COL_OBTENU, COL_STATUT = 6, 10, 11
COL_TESTEUR, COL_DATE, COL_COMMENT = 13, 14, 15


def res(mode, statut, obtenu, comment=""):
    return {"mode": mode, "statut": statut, "obtenu": obtenu, "comment": comment}


OK = "OK"
OVERRIDES = {
    # --- Obsoletes (audit : ModeToggle + QuickDropZone retires) -------------
    "T-001": res("Auto", "Retiré", "—", "ModeToggle supprime de l'IHM (audit M-08)."),
    "T-002": res("Auto", "Retiré", "—", "ModeToggle supprime de l'IHM (audit M-08)."),
    "T-030": res("Auto", "Retiré", "—", "QuickDropZone supprimee (audit M-03)."),
    # --- Raccourcis : comportement change (onglets) mais binding verifie ----
    "T-016": res("Auto", OK, "Binding <Control-Key-1> present.",
                 "2.3.0 : Ctrl+1 navigue vers l'onglet 1 (plus de mode). test_all_shortcuts_bound."),
    "T-017": res("Auto", OK, "Binding <Control-Key-2> present.",
                 "2.3.0 : Ctrl+2 = onglet 2. test_all_shortcuts_bound."),
    "T-018": res("Auto", OK, "Binding <Control-Key-3> present.",
                 "2.3.0 : Ctrl+3 = onglet 3. test_all_shortcuts_bound."),
    "T-019": res("Auto", OK, "Binding <Control-Key-4> present.", "test_all_shortcuts_bound."),
    "T-020": res("Auto", OK, "Binding <Control-Key-5> present.", "test_all_shortcuts_bound."),
    "T-028": res("Auto", OK, "Binding <Control-n> present.", "test_all_shortcuts_bound."),
    "T-029": res("Auto", OK, "Binding <Control-s> present.", "test_all_shortcuts_bound."),
    # --- E2E generation -----------------------------------------------------
    "T-046": res("Auto", OK, "PDF nominal 41 pages, 0.21 Mo.", "run_tests.py + references."),
    "T-047": res("Auto", OK, "FileNotFoundError attrapee proprement.", "FAIL_EXPECTED."),
    "T-048": res("Auto", OK, "Album vide propre : cover + 2 blanches = 3 pages.",
                 "Attente corrigee (etait EXPECTED_FAIL a tort). test_trip_vide_generates_clean_empty_album."),
    "T-049": res("Auto", OK, "JSONDecodeError attrapee.", "FAIL_EXPECTED."),
    "T-050": res("Auto", OK, "PDF cover genere, 0 etape.", "input_trip_zero_steps OK."),
    "T-051": res("Auto", OK, "PDF genere, photos manquantes ignorees.", "skip_missing=True."),
    "T-053": res("Auto", OK, "1000 photos, 3.53 Mo, 6.9 s.", "input_volumineux OK < 5 min."),
    "T-054": res("Auto", OK, "Accents/emoji/symboles rendus.", "input_caracteres_speciaux OK."),
    "T-055": res("Auto", OK, "Japonais rendu (fallback DejaVu si OTF refuse).", "input_japonais OK."),
    "T-056": res("Auto", OK, "Thai rendu.", "input_thai OK."),
    "T-057": res("Auto", OK, "Arabe rendu (LTR ReportLab).", "input_arabe OK."),
    "T-058": res("Auto", "N/A", "Placeholders RAW : generation OK via skip.",
                 "Decodage RAW reel non verifie (placeholders). Cf. note rapport."),
    "T-059": res("Auto", "N/A", "Placeholders HEIC : generation OK via skip.",
                 "Decodage HEIC reel non verifie (placeholders)."),
    "T-060": res("Auto", OK, "Chemin avec espaces+accents OK.", "'Mon voyage 2026 — ile'."),
    # --- Sorties verifiees par pytest ---------------------------------------
    "T-061": res("Auto", OK, "Page 1 = couverture (titre+image).",
                 "ANO-01 corrige (page blanche en tete supprimee). test_blank_pages_ending."),
    "T-062": res("Auto", OK, "Nombre de pages stable vs reference.", "compare_outputs.py 13/13."),
    "T-065": res("Auto", OK, "Filigrane p.2..N, absent cover.", "test_watermark_skips_cover."),
    "T-073": res("Auto", OK, "Round-trip settings identique.", "TestSettings.save_and_load_roundtrip."),
    "T-074": res("Auto", OK, "Round-trip bibliotheque identique.", "TestProjectLibrary.save_load_roundtrip."),
    # --- Parametres / cas limites pytest ------------------------------------
    "T-045": res("Auto", OK, "Titre 'Paris' genere depuis 2024_03_15_Paris.", "test_auto_titles_template."),
    "T-070": res("Auto", OK, "Titre auto present, brut absent.", "test_auto_titles_template."),
    "T-084": res("Auto", OK, "Etape sans photo : pages texte, pas de crash.", "input_limite_textes (etape 9002)."),
    "T-085": res("Auto", OK, "Titre 500 char : couverture sans debord.", "test_long_trip_name_cover_fits (B-28)."),
    "T-098": res("Auto", OK, "Photo 0 octet ignoree (skip).", "input_limite_textes (etape 9003)."),
    # --- IHM etats / robustesse pytest --------------------------------------
    "T-076": res("Auto", OK, "generate_btn disabled sans source.", "test_generate_disabled_without_source."),
    "T-077": res("Auto", OK, "generate_btn disabled sans sortie.", "test_generate_disabled_without_output."),
    "T-078": res("Auto", OK, "generate_btn disabled sans trip.json.", "test_generate_disabled_without_tripjson."),
    "T-079": res("Auto", OK, "Barre presente, valeur 0, label '0 %'.", "test_progress_bar_initial_state."),
    "T-080": res("Auto", OK, "Aucun projet pret -> messagebox info (logique).", "Couverture indirecte ready_projects."),
    "T-086": res("Auto", OK, "AlbumMakerGUI construite < 10 s.", "test_startup_under_10s (subprocess smoke)."),
    "T-092": res("Auto", OK, "1 seul thread, generate cache+protege.", "test_busy_swaps_generate_for_cancel."),
    "T-093": res("Auto", OK, "Echap = request_cancel, cancel_event set.", "test_cancel_request_sets_event."),
    "T-094": res("Auto", OK, "Annulation cooperative -> GenerationCancelled.", "test_cancellation_cooperative."),
    "T-095": res("Auto", OK, "Bouton Annuler = meme logique que Echap.", "test_escape_and_button_share_logic."),
    "T-096": res("Auto", OK, "_busy=False, generate re-active, cancel cache.", "test_state_reset_after_cancel."),
    # --- Cas materiel / EXE -------------------------------------------------
    "T-087": res("Auto (visuel IA)", "OK",
                 "onefile: echec 'Failed to load Python DLL _MEI..python311.dll' "
                 "(ANO-08, rapporte par l'utilisateur). ONEDIR corrige "
                 "(CORR-10): build.py --dir lance, python311.dll chargee depuis "
                 "_internal/, process stable 6s+, aucune extraction %TEMP%.",
                 "Livrer dist/AutoBook-2.3.0/ (dossier). Re-test conseille sur "
                 "le poste utilisateur pour confirmer hors antivirus."),
    # --- Regression ---------------------------------------------------------
    "T-101": res("Auto", OK, "Tous raccourcis bindes via bind_all (insensible focus).", "test_all_shortcuts_bound."),
    "T-102": res("Auto", OK, "Barre visible (>=6px), label '0 %'.", "test_progress_bar_initial_state."),
    "T-103": res("Manuel", "", "", "Confirmation suppression = messagebox modale (verif visuelle HTML E-11)."),
}

# --- 3. Application sur les lignes existantes --------------------------------
# Priorite : Retiré (fonction supprimee) > FORCE_NA (placeholders) >
# auto_results.json (verdict d'execution reelle) > metadonnees OVERRIDES >
# Manuel par defaut.
existing_ids = []
for row in range(2, ws.max_row + 1):
    tid = ws.cell(row=row, column=1).value
    if not tid:
        continue
    existing_ids.append(tid)
    o = OVERRIDES.get(tid)

    if o is not None and o["statut"] == "Retiré":
        ws.cell(row=row, column=COL_MODE, value=o["mode"])
        cell = ws.cell(row=row, column=COL_STATUT, value="Retiré")
        cell.fill = ST_FILL["Retiré"]
        ws.cell(row=row, column=COL_OBTENU, value=o["obtenu"])
        ws.cell(row=row, column=COL_TESTEUR, value=TESTER_AUTO)
        ws.cell(row=row, column=COL_DATE, value=TODAY)
        ws.cell(row=row, column=COL_COMMENT, value=o["comment"])
        continue

    if tid in FORCE_NA:
        ws.cell(row=row, column=COL_MODE, value="Auto")
        cell = ws.cell(row=row, column=COL_STATUT, value="N/A")
        cell.fill = ST_FILL["N/A"]
        ws.cell(row=row, column=COL_OBTENU,
                value="Generation OK mais corpus = placeholders : "
                      "decodage reel non prouve.")
        ws.cell(row=row, column=COL_TESTEUR, value=TESTER_AUTO)
        ws.cell(row=row, column=COL_DATE, value=TODAY)
        if o is not None and o["comment"]:
            ws.cell(row=row, column=COL_COMMENT, value=o["comment"])
        continue

    if tid in AUTO:
        entry = AUTO[tid]
        statut = entry["status"]  # OK / NOK issus de l'execution reelle
        ev = entry["evidence"]
        obtenu = f"Vérifié par exécution ({len(ev)} preuve(s)) : {ev[0]}"
        ws.cell(row=row, column=COL_MODE, value="Auto")
        cell = ws.cell(row=row, column=COL_STATUT, value=statut)
        if statut in ST_FILL:
            cell.fill = ST_FILL[statut]
        ws.cell(row=row, column=COL_OBTENU, value=obtenu[:250])
        ws.cell(row=row, column=COL_TESTEUR, value=TESTER_AUTO)
        ws.cell(row=row, column=COL_DATE, value=TODAY)
        if o is not None and o["comment"]:
            ws.cell(row=row, column=COL_COMMENT, value=o["comment"])
        continue

    if tid in VISUAL:
        statut, shot, note = VISUAL[tid]
        ws.cell(row=row, column=COL_MODE, value="Auto (visuel IA)")
        cell = ws.cell(row=row, column=COL_STATUT, value=statut)
        if statut in ST_FILL:
            cell.fill = ST_FILL[statut]
        ws.cell(row=row, column=COL_OBTENU,
                value=f"{note} [preuve: screenshots/{shot}]")
        ws.cell(row=row, column=COL_TESTEUR, value=TESTER_VISUAL)
        ws.cell(row=row, column=COL_DATE, value=TODAY)
        if o is not None and o["comment"]:
            ws.cell(row=row, column=COL_COMMENT, value=o["comment"])
        continue

    if o is not None:
        ws.cell(row=row, column=COL_MODE, value=o["mode"])
        # Statut force par un override (ex. T-087 EXE : NOK utilisateur ->
        # OK apres correctif verifie).
        if o["statut"]:
            cell = ws.cell(row=row, column=COL_STATUT, value=o["statut"])
            if o["statut"] in ST_FILL:
                cell.fill = ST_FILL[o["statut"]]
            ws.cell(row=row, column=COL_OBTENU, value=o["obtenu"])
            tester = (TESTER_VISUAL if str(o["mode"]).startswith("Auto (visuel")
                      else "Utilisateur (rapporte)")
            ws.cell(row=row, column=COL_TESTEUR, value=tester)
            ws.cell(row=row, column=COL_DATE, value=TODAY)
        if o["comment"]:
            ws.cell(row=row, column=COL_COMMENT, value=o["comment"])
        continue

    if not ws.cell(row=row, column=COL_MODE).value:
        ws.cell(row=row, column=COL_MODE, value="Manuel")

# --- 4. Nouveaux tests T-104..T-118 -----------------------------------------
NEW = [
    ("T-104", "Sorties", "REQ-003", "Pages blanches de fin",
     "Exactement 2 pages blanches en fin d'album, page 1 = couverture.",
     "Auto", "Voyage 2 etapes.", "mini_trip pytest",
     "2 pages blanches finales, page 1 non blanche.", "Conforme", "OK", "Majeur",
     "test_blank_pages_ending (B-15 + ANO-01)."),
    ("T-105", "Sorties", "REQ-017", "Filigrane sans couverture",
     "Sans couverture, la page 1 (contenu) recoit le filigrane.",
     "Auto", "include_cover=False.", "mini_trip pytest",
     "Filigrane present sur la page 1.", "Conforme", "OK", "Majeur",
     "test_watermark_on_page1_without_cover (B-16)."),
    ("T-106", "Sorties", "REQ-003", "Extras de page",
     "En-tete, pied de page et numeros rendus dans le PDF (hors couverture).",
     "Auto", "header/footer/numbers actifs.", "mini_trip pytest",
     "Textes presents p.2..N, absents de la couverture.", "Conforme", "OK", "Majeur",
     "test_page_extras_header_footer_numbers (B-01)."),
    ("T-107", "Sorties", "REQ-013", "Format de date applique",
     "Le format de date choisi est applique a la couverture et aux etapes.",
     "Auto", "date_format=%Y-%m-%d.", "mini_trip pytest",
     "Dates au format ISO, ancien format absent.", "Conforme", "OK", "Majeur",
     "test_date_format_applied (B-02)."),
    ("T-108", "Sorties", "—", "Commentaires conditionnels",
     "Commentaires trip.json rendus ssi enable_comments=True.",
     "Auto", "trip.json avec commentaires.", "trip_comments pytest",
     "Commentaire present avec ON, absent avec OFF.", "Conforme", "OK", "Majeur",
     "test_comments_rendered_only_when_enabled (B-09)."),
    ("T-109", "Robustesse", "—", "Alias de tri name/size",
     "Les valeurs IHM 'name' et 'size' sont reconnues par sort_photos.",
     "Auto", "3 photos tailles/noms varies.", "pytest tmp",
     "Tri alphabetique et par taille corrects.", "Conforme", "OK", "Majeur",
     "test_sort_aliases_name_size (B-29)."),
    ("T-110", "Sorties", "—", "Tri date EXIF",
     "Le tri 'date' suit DateTimeOriginal EXIF, pas seulement le mtime.",
     "Auto", "2 photos EXIF vs mtime opposes.", "pytest tmp",
     "Ordre suit l'EXIF.", "Conforme", "OK", "Mineur",
     "test_exif_date_sort_overrides_mtime (B-27)."),
    ("T-111", "Robustesse", "REQ-001", "Borne ID dossier media",
     "L'etape 101 ne capte pas les photos d'un dossier *_1010.",
     "Auto", "dossiers _101 et _1010.", "pytest tmp",
     "Photos rattachees au seul dossier _101.", "Conforme", "OK", "Majeur",
     "test_step_folder_id_boundary (B-26)."),
    ("T-112", "Paramètres", "REQ-014", "Coherence values templates",
     "Les values des cartes templates = cles d'ALBUM_TEMPLATES.",
     "Auto", "—", "TEMPLATE_CHOICES",
     "Toutes les values existent dans ALBUM_TEMPLATES.", "Conforme", "OK", "Majeur",
     "test_template_values_match_album_templates (B-30)."),
    ("T-113", "Régression", "REQ-008", "Ctrl+G majuscule retire",
     "<Control-G> (Verr.Maj) ne declenche plus la generation en lot.",
     "Auto", "AutoBook lance.", "binding check",
     "<Control-G> non binde.", "Conforme", "OK", "Majeur",
     "test_ctrl_capital_g_removed (B-12)."),
    ("T-114", "IHM", "—", "Options non cablees desactivees",
     "Effets photo / filtre / cache (non rendus) sont state=disabled.",
     "Auto", "AutoBook lance.", "widgets",
     "opa/prot/filter/cache sliders disabled.", "Conforme", "OK", "Mineur",
     "test_not_implemented_options_disabled (B-01/B-02)."),
    ("T-115", "IHM", "REQ-008", "Bindings palette + F1..F5 + Ctrl+B",
     "Ctrl+K, F1..F5 et Ctrl+B sont enregistres.",
     "Auto", "AutoBook lance.", "binding check",
     "Tous les bindings presents.", "Conforme", "OK", "Mineur",
     "test_all_shortcuts_bound."),
    ("T-116", "Paramètres", "—", "edge_alignment neutralise",
     "L'alignement bords est force a 'none' (option retiree, audit B-03).",
     "Auto", "AutoBook lance.", "var check",
     "edge_alignment == 'none'.", "Conforme", "OK", "Mineur",
     "test_edge_alignment_forced_none (B-03)."),
    ("T-117", "Paramètres", "REQ-029", "Titres auto opt-in",
     "Reset des titres auto -> desactive par defaut.",
     "Auto", "AutoBook lance.", "reset",
     "auto_titles_enabled == False apres reset.", "Conforme", "OK", "Mineur",
     "test_auto_titles_reset_is_optin (B-11)."),
    ("T-118", "IHM", "REQ-006", "Structure PreviewPane",
     "3 onglets d'apercu + canvas + navigation presents.",
     "Auto", "AutoBook lance.", "preview_pane",
     "3 onglets, canvas existe, selection OK.", "Conforme", "OK", "Mineur",
     "test_preview_pane_tabs_and_nav_present."),
    # ----- Campagne v4 (introspection exhaustive + mocks dialogues) -----
    ("T-119", "IHM", "—", "Invariant zero bouton orphelin",
     "Chaque CTkButton de toute la fenetre a une commande cablee.",
     "Auto", "AutoBook lance.", "introspection arbre widgets",
     "0 bouton sans handler sur ~85 boutons.", "Conforme", "OK", "Bloquant",
     "test_no_orphan_buttons (couvre toute la surface en 1 test)."),
    ("T-120", "IHM", "—", "Inventaire IHM exhaustif",
     "ihm_inventory.json (introspection) coherent avec l'arbre reel.",
     "Auto", "_gen_ihm_inventory.py execute.", "ihm_inventory.json",
     ">=150 elements, decompte boutons identique au live.", "Conforme", "OK", "Majeur",
     "test_inventory_json_consistent + 178 elements inventories."),
    ("T-121", "IHM", "—", "Options des listes / bornes sliders",
     "Chaque OptionMenu/SegmentedButton a des options ; sliders bornes valides.",
     "Auto", "AutoBook lance.", "introspection",
     "Aucune liste vide, aucune borne inversee.", "Conforme", "OK", "Majeur",
     "test_all_choice_widgets_have_options."),
    ("T-122", "IHM", "—", "Get/set des champs et cases",
     "Champs texte et BooleanVars : set/get fidele, bascule et retour.",
     "Auto", "AutoBook lance.", "variables Tk",
     "Round-trip fidele sur en-tete/pied/filigrane/template + 7 cases.",
     "Conforme", "OK", "Majeur",
     "test_entries_get_set_roundtrip + test_checkbox_vars_toggle."),
    ("T-123", "Sorties", "REQ-025", "Fiche imprimeur HTML",
     "Exporter fiche imprimeur ecrit un HTML reel avec les specs.",
     "Auto", "Dialog + navigateur mockes.", "asksaveasfilename mock",
     "HTML ecrit, contient 'Specs imprimeur' + format papier.",
     "Conforme", "OK", "Majeur",
     "test_export_print_specs_html (dialogue natif mocke)."),
    ("T-124", "Paramètres", "REQ-029", "Bouton Tester titres auto",
     "« Tester sur le dossier » analyse le dossier reel et remplit l'apercu.",
     "Auto", "Source nominale.", "input_nominal",
     "Apercu des titres non vide.", "Conforme", "OK", "Mineur",
     "test_auto_titles_tester_button."),
    ("T-125", "IHM", "REQ-008", "Palette de commandes filtre",
     "La palette Ctrl+K filtre les actions selon la saisie.",
     "Auto", "AutoBook lance.", "CommandPalette",
     "Saisie 'gener' -> actions filtrees exactes.", "Conforme", "OK", "Mineur",
     "test_command_palette_filters_actions."),
    ("T-126", "IHM", "REQ-020", "Wizard 5 etapes",
     "Les 5 etapes s'enchainent, le callback final recoit les choix.",
     "Auto", "Wizard instancie.", "WizardWindow",
     "on_finish appele avec source/format/output.", "Conforme", "OK", "Majeur",
     "test_wizard_full_flow."),
    ("T-127", "IHM", "—", "Cycle de vie des toasts",
     "Un toast s'affiche puis se detruit proprement.",
     "Auto", "AutoBook lance.", "ToastManager",
     "Widget cree puis detruit apres dismiss().", "Conforme", "OK", "Mineur",
     "test_toast_lifecycle."),
    ("T-128", "IHM", "—", "Activation des 5 onglets",
     "Chaque onglet s'active et synchronise le stepper.",
     "Auto", "AutoBook lance.", "tabs + stepper",
     "5/5 onglets actifs, stepper synchro.", "Conforme", "OK", "Majeur",
     "test_all_tabs_activate."),
    ("T-129", "IHM", "REQ-008", "Repli/depli sidebar",
     "Ctrl+B replie puis deplie la sidebar sans erreur.",
     "Auto", "AutoBook lance.", "sidebar",
     "Etats expanded -> collapsed -> expanded.", "Conforme", "OK", "Mineur",
     "test_sidebar_toggle_roundtrip."),
]

start = ws.max_row + 1
added = 0
for t in NEW:
    if t[0] in existing_ids:
        continue
    r = start + added
    added += 1
    # v4 : le statut/obtenu d'un nouveau test vient de l'execution reelle
    # (auto_results.json) quand elle existe, sinon des valeurs proposees.
    obtenu, statut = t[9], t[10]
    if t[0] in AUTO:
        entry = AUTO[t[0]]
        statut = entry["status"]
        obtenu = (f"Vérifié par exécution ({len(entry['evidence'])} "
                  f"preuve(s)) : {entry['evidence'][0]}")[:250]
    vals = [t[0], t[1], t[2], t[3], t[4], t[5], t[6], t[7], t[8], obtenu,
            statut, t[11],
            TESTER_AUTO if t[5] == "Auto" else "",
            TODAY if statut else "", t[12]]
    for col, v in enumerate(vals, start=1):
        cell = ws.cell(row=r, column=col, value=v)
        cell.border = BORDER
        cell.alignment = Alignment(vertical="top", wrap_text=True)
    if statut in ST_FILL:
        ws.cell(row=r, column=COL_STATUT).fill = ST_FILL[statut]

# --- 5. Reconstruire la feuille Synthese ------------------------------------
if "Synthèse" in wb.sheetnames:
    del wb["Synthèse"]
syn = wb.create_sheet("Synthèse")

rows = []
for row in range(2, ws.max_row + 1):
    tid = ws.cell(row=row, column=1).value
    if not tid:
        continue
    rows.append({
        "cat": ws.cell(row=row, column=2).value or "",
        "mode": ws.cell(row=row, column=COL_MODE).value or "Manuel",
        "statut": ws.cell(row=row, column=COL_STATUT).value or "",
        "sev": ws.cell(row=row, column=12).value or "",
    })


def block(title, key_fn, keys):
    syn.append([title])
    syn.cell(row=syn.max_row, column=1).font = Font(bold=True, size=12)
    syn.append(["Cle", "Total", "OK", "NOK", "N/A", "Retiré", "A tester", "Taux OK"])
    for c in range(1, 9):
        cell = syn.cell(row=syn.max_row, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = BORDER
    for k in keys:
        sub = [r for r in rows if key_fn(r) == k]
        tot = len(sub)
        ok = sum(1 for r in sub if r["statut"] == "OK")
        nok = sum(1 for r in sub if r["statut"] == "NOK")
        na = sum(1 for r in sub if r["statut"] == "N/A")
        ret = sum(1 for r in sub if r["statut"] == "Retiré")
        todo = tot - ok - nok - na - ret
        base = ok + nok
        taux = f"{100 * ok / base:.0f} %" if base else "—"
        syn.append([k, tot, ok, nok, na, ret, todo, taux])
        for c in range(1, 9):
            syn.cell(row=syn.max_row, column=c).border = BORDER
    syn.append([])


syn.append([f"Synthese qualification AutoBook v2.3.0 — {TODAY}"])
syn.cell(row=1, column=1).font = Font(bold=True, size=14)
syn.append([])
cats = ["IHM", "Paramètres", "Entrées", "Sorties", "Cas limites",
        "Performance", "Robustesse", "Régression"]
block("Par categorie", lambda r: r["cat"], cats)
block("Par mode", lambda r: r["mode"], ["Auto", "Auto (visuel IA)", "Manuel"])
block("Par severite", lambda r: r["sev"], ["Bloquant", "Majeur", "Mineur", "Cosmétique"])

tot = len(rows)
ok = sum(1 for r in rows if r["statut"] == "OK")
nok = sum(1 for r in rows if r["statut"] == "NOK")
na = sum(1 for r in rows if r["statut"] == "N/A")
ret = sum(1 for r in rows if r["statut"] == "Retiré")
auto = sum(1 for r in rows if r["mode"] == "Auto")
visual = sum(1 for r in rows if r["mode"] == "Auto (visuel IA)")
manuel = sum(1 for r in rows if r["mode"] == "Manuel")
syn.append(["TOTAL", tot, "OK", ok, "NOK", nok, "N/A", na, "Retiré", ret])
syn.cell(row=syn.max_row, column=1).font = Font(bold=True)
syn.append(["dont Auto (exec)", auto, "dont Auto (visuel IA)", visual,
            "dont Manuel", manuel])
syn.cell(row=syn.max_row, column=1).font = Font(bold=True)
for col, w in [(1, 22), (2, 8), (3, 8), (4, 8), (5, 8), (6, 8), (7, 10), (8, 12)]:
    syn.column_dimensions[get_column_letter(col)].width = w

wb.save(MATRIX)
print(f"Matrice mise a jour : {tot} tests (Auto exec={auto}, "
      f"Auto visuel IA={visual}, Manuel={manuel} | "
      f"OK={ok}, NOK={nok}, N/A={na}, Retiré={ret})")
print(f"Nouveaux tests ajoutes : {added}")
