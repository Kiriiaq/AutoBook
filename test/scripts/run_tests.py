#!/usr/bin/env python3
"""run_tests.py — Orchestrateur de la qualification automatique.

Usage :
    python test/scripts/run_tests.py                 # E2E : tous les inputs
    python test/scripts/run_tests.py input_nominal   # E2E : un seul
    python test/scripts/run_tests.py --as-reference  # ecrit aussi dans outputs_reference/
    python test/scripts/run_tests.py --quick         # saute les inputs lents
    python test/scripts/run_tests.py --all           # v4 : pytest + E2E ->
                                                     #   auto_results.json (statut par ID T-xxx)

Sorties :
    test/outputs_reels/<input_name>.pdf
    test/outputs_reels/run_log.json
    test/outputs_reels/auto_results.json   (mode --all)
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

# Tracabilite v4 : chaque input E2E couvre ces IDs de la matrice.
# Un input OK marque ses IDs "OK" ; un FAIL inattendu les marque "NOK".
E2E_MATRIX_IDS = {
    "input_nominal": ["T-046", "T-062", "T-089"],
    "input_vide": ["T-047"],
    "input_trip_vide": ["T-048"],
    "input_trip_malforme": ["T-049"],
    "input_trip_zero_steps": ["T-050"],
    "input_photos_manquantes": ["T-051"],
    "input_volumineux": ["T-053"],
    "input_caracteres_speciaux": ["T-054"],
    "input_japonais": ["T-055", "T-071"],
    "input_thai": ["T-056", "T-072"],
    "input_arabe": ["T-057"],
    "input_photos_raw": ["T-058"],
    "input_photos_heic": ["T-059"],
    "Mon voyage 2026 — île": ["T-060"],
    "input_trip_corrupt": ["T-097"],
    "input_limite_textes": ["T-084", "T-085", "T-098"],
}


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


def run_pytest_traced() -> dict | None:
    """Lance pytest en sous-processus avec le hook de tracabilite (v4).

    Retourne le contenu de pytest_results.json (verdicts + IDs T-xxx par
    test), ou None si pytest n'a pas pu produire le fichier.
    """
    import os
    import subprocess

    results_file = OUTPUTS_REELS / "pytest_results.json"
    OUTPUTS_REELS.mkdir(parents=True, exist_ok=True)
    if results_file.exists():
        results_file.unlink()
    env = dict(os.environ)
    env["AUTOBOOK_QA_RESULTS"] = str(results_file)
    print("Pytest (trace vers la matrice)...")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "-q", "--tb=line"],
        cwd=str(PROJECT_ROOT), env=env, capture_output=True, text=True,
        timeout=900,
    )
    tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "?"
    print(f"  pytest : {tail}")
    if not results_file.exists():
        print("  [WARN] pytest_results.json absent — trace indisponible")
        return None
    return json.loads(results_file.read_text(encoding="utf-8"))


def write_auto_results(e2e_results: list, pytest_data: dict | None) -> None:
    """Fusionne pytest + E2E en auto_results.json : statut reel par T-xxx.

    Regle : un ID est OK si TOUTES ses preuves passent ; NOK des qu'une
    echoue. Les preuves (nodeid pytest / input E2E) sont conservees pour
    l'audit.
    """
    merged: dict[str, dict] = {}

    def feed(tid: str, ok: bool, evidence: str):
        entry = merged.setdefault(tid, {"status": "OK", "evidence": []})
        entry["evidence"].append(evidence)
        if not ok:
            entry["status"] = "NOK"

    if pytest_data:
        for rec in pytest_data.get("records", []):
            for tid in rec.get("matrix_ids", []):
                feed(tid, rec["outcome"] == "passed",
                     f"pytest {rec['nodeid']} [{rec['outcome']}]")

    for res in e2e_results:
        tids = E2E_MATRIX_IDS.get(res["input"], [])
        ok = res["status"] in ("OK", "FAIL_EXPECTED")
        if res["status"] == "SKIPPED":
            continue
        for tid in tids:
            feed(tid, ok, f"e2e {res['input']} [{res['status']}]")

    out = OUTPUTS_REELS / "auto_results.json"
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "counts": {
            "ids_total": len(merged),
            "ok": sum(1 for v in merged.values() if v["status"] == "OK"),
            "nok": sum(1 for v in merged.values() if v["status"] == "NOK"),
        },
        "results": dict(sorted(merged.items())),
    }
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False),
                   encoding="utf-8")
    print(f"auto_results.json : {payload['counts']['ids_total']} IDs "
          f"({payload['counts']['ok']} OK, {payload['counts']['nok']} NOK)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", help="Nom d'un input specifique (sinon tous).")
    parser.add_argument("--as-reference", action="store_true",
                        help="Ecrit aussi les PDF dans outputs_reference/.")
    parser.add_argument("--quick", action="store_true",
                        help="Saute les inputs lents (input_volumineux).")
    parser.add_argument("--clean", action="store_true",
                        help="Nettoie outputs_reels/ avant d'executer.")
    parser.add_argument("--all", action="store_true",
                        help="v4 : pytest + E2E -> auto_results.json.")
    args = parser.parse_args()

    pytest_data = run_pytest_traced() if args.all else None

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

    # v4 : fusion pytest + E2E -> statut reel par ID de matrice
    if args.all:
        write_auto_results(results, pytest_data)
        if pytest_data is not None and pytest_data.get("exitstatus", 1) != 0:
            print("[WARN] pytest a rapporte des echecs — voir auto_results.json")
            return 1

    # Retour non-zero si un fail inattendu
    return 0 if n_fail_unexpected == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
