#!/usr/bin/env python3
"""compare_outputs.py — Compare outputs_reels/*.pdf vs outputs_reference/*.pdf.

Verifications par PDF :
- existence du fichier de reference
- nombre de pages identique (PyMuPDF si disponible, sinon taille fichier ±5 %)
- hash SHA-256 du texte extrait (signature stable au fil des regenerations
  si seul le timestamp/seed change, ce qui n'est pas le cas pour AutoBook
  -> on tolere donc une difference textuelle limitee).

Sortie :
- test/outputs_reels/diff_report.md (Markdown lisible)
- code retour 0 si tout OK, 1 si differences detectees

Usage :
    python test/scripts/compare_outputs.py
    python test/scripts/compare_outputs.py --strict   # diff binaire byte-a-byte
    python test/scripts/compare_outputs.py --tolerance 0.10  # 10 % au lieu de 5 %
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TEST_DIR = SCRIPT_DIR.parent
OUTPUTS_REELS = TEST_DIR / "outputs_reels"
OUTPUTS_REFERENCE = TEST_DIR / "outputs_reference"
DIFF_REPORT = OUTPUTS_REELS / "diff_report.md"

try:
    import fitz  # PyMuPDF
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False


def sha256_file(path: Path, chunk: int = 65536) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            buf = f.read(chunk)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def pdf_info(path: Path) -> dict:
    info = {"size": path.stat().st_size, "pages": None, "text_sha256": None}
    if HAS_FITZ:
        try:
            doc = fitz.open(path)
            info["pages"] = doc.page_count
            text = "".join(page.get_text() for page in doc)
            info["text_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
            doc.close()
        except Exception as exc:
            info["error"] = f"PyMuPDF: {exc}"
    return info


def compare_pair(reel: Path, reference: Path, tolerance: float = 0.05,
                  strict: bool = False) -> dict:
    """Compare 2 PDF, retourne un dict de diagnostic."""
    result = {
        "name": reel.name,
        "reel": str(reel.relative_to(TEST_DIR)),
        "reference": str(reference.relative_to(TEST_DIR)),
        "ok": True,
        "diffs": [],
    }

    if strict:
        result["sha_reel"] = sha256_file(reel)
        result["sha_ref"] = sha256_file(reference)
        if result["sha_reel"] != result["sha_ref"]:
            result["ok"] = False
            result["diffs"].append("SHA-256 binaire different (mode strict).")
        return result

    info_reel = pdf_info(reel)
    info_ref = pdf_info(reference)
    result["reel_info"] = info_reel
    result["ref_info"] = info_ref

    # Pages
    if info_reel["pages"] is not None and info_ref["pages"] is not None:
        if info_reel["pages"] != info_ref["pages"]:
            result["ok"] = False
            result["diffs"].append(
                f"Pages : reel={info_reel['pages']} vs ref={info_ref['pages']}"
            )

    # Taille fichier (tolerance)
    if info_ref["size"] > 0:
        diff_ratio = abs(info_reel["size"] - info_ref["size"]) / info_ref["size"]
        if diff_ratio > tolerance:
            result["ok"] = False
            result["diffs"].append(
                f"Taille fichier : reel={info_reel['size']} vs "
                f"ref={info_ref['size']} (delta {diff_ratio:.1%} > {tolerance:.0%})"
            )

    # Hash texte
    if info_reel.get("text_sha256") and info_ref.get("text_sha256"):
        if info_reel["text_sha256"] != info_ref["text_sha256"]:
            result["ok"] = False
            result["diffs"].append("Hash SHA-256 du texte extrait different.")

    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true",
                        help="Comparaison byte-a-byte (SHA-256 du fichier).")
    parser.add_argument("--tolerance", type=float, default=0.05,
                        help="Tolerance sur la taille fichier (defaut 0.05 = 5 %%).")
    args = parser.parse_args()

    if not OUTPUTS_REELS.exists():
        print(f"Aucun output reel dans {OUTPUTS_REELS}.")
        return 2
    if not OUTPUTS_REFERENCE.exists() or not any(OUTPUTS_REFERENCE.glob("*.pdf")):
        print(f"Aucun output de reference dans {OUTPUTS_REFERENCE}.")
        print("Lancez d'abord : python test/scripts/run_tests.py --as-reference")
        return 2

    # v4b : les visual_*.pdf sont des artefacts de preuve de la
    # campagne d'inspection visuelle (pas des cas E2E) — exclus.
    reel_pdfs = sorted(p for p in OUTPUTS_REELS.glob("*.pdf")
                       if not p.name.startswith("visual_"))
    if not reel_pdfs:
        print("Aucun PDF reel a comparer.")
        return 0

    print(f"Comparaison de {len(reel_pdfs)} PDF reels vs reference (PyMuPDF "
          f"{'disponible' if HAS_FITZ else 'absent'})")
    print(f"Tolerance taille : {args.tolerance:.0%}, mode strict : {args.strict}")
    print("-" * 70)

    results = []
    n_ok = 0
    n_diff = 0
    n_miss = 0
    for reel in reel_pdfs:
        ref_name = f"ref_{reel.name}"
        ref_pdf = OUTPUTS_REFERENCE / ref_name
        if not ref_pdf.exists():
            print(f"  [MISS] {reel.name:36s} reference absente ({ref_name})")
            results.append({"name": reel.name, "ok": False, "diffs": ["Reference absente"]})
            n_miss += 1
            continue
        res = compare_pair(reel, ref_pdf, tolerance=args.tolerance, strict=args.strict)
        results.append(res)
        if res["ok"]:
            print(f"  [OK]   {reel.name:36s} identique")
            n_ok += 1
        else:
            print(f"  [DIFF] {reel.name:36s} {len(res['diffs'])} difference(s)")
            for d in res["diffs"]:
                print(f"        {d}")
            n_diff += 1

    print("-" * 70)
    print(f"Total : {len(results)} | Identiques : {n_ok} | "
          f"Differences : {n_diff} | Refs manquantes : {n_miss}")

    # Rapport Markdown
    lines = []
    lines.append("# Rapport de comparaison — outputs_reels vs outputs_reference")
    lines.append("")
    lines.append(f"- PyMuPDF : {'disponible' if HAS_FITZ else 'absent'}")
    lines.append(f"- Tolerance taille fichier : {args.tolerance:.0%}")
    lines.append(f"- Mode strict : {args.strict}")
    lines.append(f"- Total compare : {len(results)}")
    lines.append(f"- Identiques : **{n_ok}**")
    lines.append(f"- Differences : **{n_diff}**")
    lines.append(f"- Refs manquantes : **{n_miss}**")
    lines.append("")
    lines.append("## Detail")
    lines.append("")
    for res in results:
        lines.append(f"### {res['name']}")
        status = "OK" if res["ok"] else "DIFF"
        lines.append(f"- Statut : **{status}**")
        if not res["ok"]:
            for d in res["diffs"]:
                lines.append(f"  - {d}")
        if "reel_info" in res:
            ri = res["reel_info"]
            rf = res["ref_info"]
            lines.append(f"- Reel : {ri.get('pages','?')} pages, "
                          f"{ri.get('size',0)/1024:.1f} Ko, "
                          f"text_hash={(ri.get('text_sha256') or '')[:12]}")
            lines.append(f"- Ref  : {rf.get('pages','?')} pages, "
                          f"{rf.get('size',0)/1024:.1f} Ko, "
                          f"text_hash={(rf.get('text_sha256') or '')[:12]}")
        lines.append("")

    DIFF_REPORT.parent.mkdir(parents=True, exist_ok=True)
    DIFF_REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nRapport : {DIFF_REPORT.relative_to(TEST_DIR)}")

    # Code retour
    return 0 if (n_diff == 0 and n_miss == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
