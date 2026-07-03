"""Pytest configuration and fixtures for AutoBook."""
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

import pytest

# ===========================================================================
# Traçabilité v4 : quand AUTOBOOK_QA_RESULTS est défini (chemin de sortie),
# chaque test est associé aux IDs de matrice (T-xxx) trouvés dans sa
# docstring et son verdict réel est journalisé. run_tests.py --all agrège
# ensuite ces verdicts dans auto_results.json (la matrice est remplie
# depuis l'exécution réelle, jamais à la main).
# ===========================================================================

_QA_OUT = os.environ.get("AUTOBOOK_QA_RESULTS")
_QA_RECORDS = []
_TID_RE = re.compile(r"\bT-\d{3}\b")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    if _QA_OUT is None:
        return
    report = outcome.get_result()
    if report.when != "call":
        return
    doc = getattr(item.function, "__doc__", "") or ""
    tids = sorted(set(_TID_RE.findall(doc)))
    _QA_RECORDS.append({
        "nodeid": item.nodeid,
        "outcome": report.outcome,          # passed / failed / skipped
        "duration_s": round(report.duration, 3),
        "matrix_ids": tids,
    })


def pytest_sessionfinish(session, exitstatus):
    if _QA_OUT is None:
        return
    out = Path(_QA_OUT)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "exitstatus": int(exitstatus),
        "records": _QA_RECORDS,
    }, indent=1, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    path = Path(tempfile.mkdtemp())
    yield path
    shutil.rmtree(path, ignore_errors=True)


@pytest.fixture
def sample_images(temp_dir):
    """Create sample images for testing."""
    from PIL import Image

    images = []
    for i in range(3):
        img_path = temp_dir / f"image_{i}.jpg"
        img = Image.new('RGB', (100, 100), color=(i * 80, i * 50, 255 - i * 50))
        img.save(str(img_path))
        images.append(img_path)
    return images
