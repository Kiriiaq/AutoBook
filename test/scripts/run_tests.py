#!/usr/bin/env python3
"""run_tests.py — Lance AutoBook headless sur chaque input et depose
les PDF dans test/outputs_reels/.

Usage :
    python test/scripts/run_tests.py                 # tous les inputs
    python test/scripts/run_tests.py input_nominal   # un seul
    python test/scripts/run_tests.py --as-reference  # ecrit aussi dans outputs_reference/
    python test/scripts/run_tests.py --quick         # uniquement inputs rapides

Sortie : test/outputs_reels/<input_name>.pdf + test/outputs_reels/run_log.json
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
import time
import traceback
from pathlib import Path

# Permet l'import de src.* depuis n'importe ou
SCRIPT_DIR = Path(__file__).resolve().parent
TEST_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = TEST_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

INPUTS = TEST_DIR / "inputs"
OUTPUTS_REELS = TEST_DIR / "outputs_reels"
OUTPUTS_REFERENCE = TEST_DIR / "outputs_reference"

logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")

# Cas qui doivent reussir
EXPECTED_OK = {
    "input_nominal",
    "input_photos_manquantes",
    "input_caracteres_speciaux",
    "input_japonais",
    "input_thai",
    "input_arabe",
    "input_photos_raw",     # rawpy peut echouer sur placeholders, c'est OK
    "input_photos_heic",    # pillow_heif idem
    "Mon voyage 2026 — île",
    "input_trip_zero_steps",  # cover seul ou message
    # CORR-01 (campagne 2026-06-12) : trip.json structurellement valide mais
    # quasi vide (nom="", 0 etape) -> l'outil genere un album vide propre.
    # Comportement verifie identique sur la baseline pre-audit : l'attente
    # EXPECTED_FAIL etait perimee, pas le code.
    "input_trip_vide",
    # CORR-02 (campagne 2026-06-12) : nouvel input limite — titre 500 chars,
    # etape sans photos, photo 0 octet (couvre T-084 / T-085 / T-098).
    "input_limite_textes",
}

# Cas qui doivent echouer "proprement" (exception attrapee, pas de plantage)
EXPECTED_FAIL = {
    "input_vide",
    "input_trip_malforme",
    "input_trip_corrupt",
}

# Cas long a passer en mode --quick
SLOW = {"input_volumineux"}


def run_one(input_name: str, output_dir: Path,
            quick: bool = False) -> dict:
    """Lance la generation sur 1 input. Retourne un dict de resultat."""
    src = INPUTS / input_name
    if not src.exists():
        return {"input": input_name, "status": "SKIPPED", "reason": "Source absente"}

    if quick and input_name in SLOW:
        return {"input": input_name, "status": "SKIPPED", "reason": "Mode quick"}

    expect_ok = input_name in EXPECTED_OK
    expect_fail = input_name in EXPECTED_FAIL

    output_pdf = output_dir / f"{_safe_name(input_name)}.pdf"
    output_dir.mkdir(parents=True, exist_ok=True)

    started = time.perf_counter()
    try:
        from src.core.models import Trip
        from src.core.pdf_generator import PDFGenerator

        trip_file = src / "trip.json"
        if not trip_file.exists():
            raise FileNotFoundError(f"trip.json absent dans {src}")

        with trip_file.open("r", encoding="utf-8") as f:
            trip_data = json.load(f)

        trip = Trip.from_json(trip_data, input_folder=src)

        pdf = PDFGenerator(
            output=str(output_pdf),
            input_folder=str(src),
            photos_per_page=2,
            include_cover=True,
            skip_missing_photos=True,
            page_format="A4",
            landscape_mode=True,
        )
        pdf.generate_pdf(trip)

        elapsed = time.perf_counter() - started
        size_mb = output_pdf.stat().st_size / 1024 / 1024 if output_pdf.exists() else 0

        result = {
            "input": input_name,
            "status": "OK" if expect_ok or not expect_fail else "UNEXPECTED_OK",
            "elapsed_s": round(elapsed, 2),
            "output": str(output_pdf.relative_to(TEST_DIR)),
            "size_mb": round(size_mb, 2),
        }
        if expect_fail:
            result["note"] = "Cet input devait echouer, mais la generation a reussi."
        return result

    except Exception as exc:
        elapsed = time.perf_counter() - started
        result = {
            "input": input_name,
            "status": "FAIL_EXPECTED" if expect_fail else "FAIL_UNEXPECTED",
            "elapsed_s": round(elapsed, 2),
            "error_type": type(exc).__name__,
            "error_msg": str(exc)[:200],
        }
        if not expect_fail:
            result["traceback"] = traceback.format_exc().splitlines()[-5:]
        return result


def _safe_name(name: str) -> str:
    """Remplace caracteres problematiques pour noms de fichiers."""
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", help="Nom d'un input specifique (sinon tous).")
    parser.add_argument("--as-reference", action="store_true",
                        help="Ecrit aussi les PDF dans outputs_reference/.")
    parser.add_argument("--quick", action="store_true",
                        help="Saute les inputs lents (input_volumineux).")
    parser.add_argument("--clean", action="store_true",
                        help="Nettoie outputs_reels/ avant d'executer.")
    args = parser.parse_args()

    if args.clean and OUTPUTS_REELS.exists():
        shutil.rmtree(OUTPUTS_REELS)
        OUTPUTS_REELS.mkdir(parents=True, exist_ok=True)
        print(f"Nettoye : {OUTPUTS_REELS}")

    if args.input:
        targets = [args.input]
    else:
        targets = sorted(p.name for p in INPUTS.iterdir() if p.is_dir())

    print(f"Cibles : {len(targets)} input(s)")
    print("-" * 70)

    results = []
    started = time.perf_counter()
    for name in targets:
        result = run_one(name, OUTPUTS_REELS, quick=args.quick)
        results.append(result)
        status = result["status"]
        elapsed = result.get("elapsed_s", "—")
        if status in ("OK",):
            extra = f" {result.get('size_mb', '?')} Mo"
            print(f"  [OK]   {name:36s} {status:18s} {elapsed:>6}s {extra}")
        elif status == "FAIL_EXPECTED":
            print(f"  [WARN] {name:36s} {status:18s} {elapsed:>6}s ({result.get('error_type')})")
        elif status == "SKIPPED":
            print(f"  [SKIP] {name:36s} {status:18s}        ({result.get('reason')})")
        else:
            print(f"  [FAIL] {name:36s} {status:18s} {elapsed:>6}s ({result.get('error_msg','')[:60]})")

        # Copie en reference si demande
        if args.as_reference and status == "OK":
            src_pdf = OUTPUTS_REELS / f"{_safe_name(name)}.pdf"
            if src_pdf.exists():
                OUTPUTS_REFERENCE.mkdir(parents=True, exist_ok=True)
                ref_pdf = OUTPUTS_REFERENCE / f"ref_{_safe_name(name)}.pdf"
                shutil.copy2(src_pdf, ref_pdf)

    total_elapsed = round(time.perf_counter() - started, 2)
    print("-" * 70)
    n_ok = sum(1 for r in results if r["status"] == "OK")
    n_fail_unexpected = sum(1 for r in results if r["status"] == "FAIL_UNEXPECTED")
    n_fail_expected = sum(1 for r in results if r["status"] == "FAIL_EXPECTED")
    n_skipped = sum(1 for r in results if r["status"] == "SKIPPED")
    print(f"Total : {len(results)} | OK : {n_ok} | "
          f"FAIL attendu : {n_fail_expected} | FAIL inattendu : {n_fail_unexpected} | "
          f"Skipped : {n_skipped}  ({total_elapsed}s)")

    # Log JSON
    log_file = OUTPUTS_REELS / "run_log.json"
    OUTPUTS_REELS.mkdir(parents=True, exist_ok=True)
    log_file.write_text(json.dumps({
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "total_elapsed_s": total_elapsed,
        "summary": {
            "ok": n_ok, "fail_expected": n_fail_expected,
            "fail_unexpected": n_fail_unexpected, "skipped": n_skipped,
        },
        "results": results,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nLog : {log_file.relative_to(TEST_DIR)}")

    # Retour non-zero si un fail inattendu
    return 0 if n_fail_unexpected == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
