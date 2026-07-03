# -*- coding: utf-8 -*-
"""Genere test/.test_state.json : hash SHA-256 + date de chaque fichier source
au moment de la qualification. Permet a la prochaine campagne de detecter
quels fichiers ont change (Phase 0)."""
import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "src"

def sha(p):
    """SHA-256 du contenu avec fins de ligne normalisees (CORR-05).

    Hasher les octets bruts rendait le scelle invalide apres un simple
    checkout git (autocrlf reecrit LF -> CRLF sans changer le contenu
    logique) : 16 faux positifs detectes en Phase 0 de la campagne v4.
    """
    h = hashlib.sha256()
    h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()

files = {}
for p in sorted(SRC.rglob("*.py")):
    rel = p.relative_to(ROOT).as_posix()
    st = p.stat()
    files[rel] = {
        "sha256": sha(p),
        "size": st.st_size,
        "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
    }
# Entrees applicatives a la racine
for name in ("main.py", "build.py"):
    p = ROOT / name
    if p.exists():
        st = p.stat()
        files[name] = {"sha256": sha(p), "size": st.st_size,
                       "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")}

try:
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                     text=True).strip()
except Exception:
    commit = None

state = {
    "tool": "AutoBook",
    "version": "2.3.0",
    "qualified_at": datetime.now().isoformat(timespec="seconds"),
    "git_commit": commit,
    "source_count": len(files),
    "files": files,
}
out = ROOT / "test" / ".test_state.json"
out.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
print(f".test_state.json : {len(files)} fichiers source, commit {commit[:8] if commit else '—'}")
