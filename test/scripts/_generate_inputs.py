#!/usr/bin/env python3
"""Genere tous les dossiers test/inputs/* avec trip.json + photos.

Chaque dossier est realiste (cas Polarsteps : trip.json + dossiers d'etapes
contenant `photos/*.jpg`). Photos = petits JPG 200x150 generes via Pillow.

Usage :
    python test/scripts/_generate_inputs.py
"""

from __future__ import annotations

import json
import logging
import random
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

TEST_DIR = Path(__file__).resolve().parent.parent
INPUTS = TEST_DIR / "inputs"

# Palette pour les vignettes generees (varie par index pour identification visuelle)
PALETTE = [
    (59, 130, 246), (16, 185, 129), (245, 158, 11), (239, 68, 68),
    (139, 92, 246), (6, 182, 212), (236, 72, 153), (251, 146, 60),
    (132, 204, 22), (14, 165, 233), (168, 85, 247), (244, 63, 94),
]


def _clean(name: str) -> str:
    """Identique a src/utils/path_utils.clean_folder_name."""
    import re
    name = "".join(c for c in unicodedata.normalize("NFD", name)
                    if unicodedata.category(c) != "Mn")
    name = re.sub(r"[#&()[\]{}<>!@$%^*+=|\\:;\'\",?~`]", "", name)
    name = name.replace(" ", "-")
    name = re.sub(r"-+", "-", name).strip("-").lower()
    return name


def _ts(year=2024, month=3, day=15, hour=10) -> int:
    return int(datetime(year, month, day, hour, tzinfo=timezone.utc).timestamp())


def make_photo(target: Path, label: str, index: int, w: int = 200, h: int = 150) -> None:
    """Cree une vignette JPG identifiable visuellement."""
    color = PALETTE[index % len(PALETTE)]
    img = Image.new("RGB", (w, h), color)
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    draw.text((10, 10), label, fill="white", font=font)
    draw.text((10, h - 26), f"#{index}", fill="white", font=font)
    target.parent.mkdir(parents=True, exist_ok=True)
    img.save(target, "JPEG", quality=80)


def make_step_dict(step_id: int, name: str, location_name: str,
                   country: str, date: datetime, n_photos: int,
                   description: str = "") -> dict:
    return {
        "id": step_id,
        "uuid": f"uuid-step-{step_id:04d}",
        "name": name,
        "display_name": name,
        "description": description or f"Etape {step_id} : {location_name}",
        "start_time": date.timestamp(),
        "location": {
            "lat": 48.8566 + random.uniform(-10, 10),
            "lon": 2.3522 + random.uniform(-10, 10),
            "name": location_name,
            "detail": country,
        },
        "_n_photos": n_photos,  # marker pour la phase de creation des dossiers
    }


def write_trip(folder: Path, trip_name: str, steps: list,
               start_date: datetime, end_date: datetime,
               cover_photo: str = "cover.jpg") -> None:
    folder.mkdir(parents=True, exist_ok=True)
    payload = {
        "name": trip_name,
        "start_date": start_date.timestamp(),
        "end_date": end_date.timestamp(),
        "cover_photo_path": cover_photo,
        "all_steps": [{k: v for k, v in s.items() if not k.startswith("_")} for s in steps],
    }
    (folder / "trip.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    # Cree les sous-dossiers et photos
    for s in steps:
        step_folder_name = f"{_clean(s['name'])}_{s['id']}"
        photos_dir = folder / step_folder_name / "photos"
        for i in range(s["_n_photos"]):
            make_photo(photos_dir / f"photo_{i:03d}.jpg",
                       label=s["location"]["name"][:18],
                       index=s["id"] * 10 + i)


# ====================== GENERATEURS PAR CAS ======================

def gen_nominal():
    """T-046 : 10 etapes, 50 photos JPG."""
    folder = INPUTS / "input_nominal"
    base = datetime(2024, 3, 15, tzinfo=timezone.utc)
    steps = [
        make_step_dict(101, "Paris", "Paris", "France", base, 6,
                        "Tour Eiffel, Louvre, Notre-Dame."),
        make_step_dict(102, "Lyon", "Lyon", "France", base + timedelta(days=2), 5,
                        "Vieux Lyon, traboules, gastronomie."),
        make_step_dict(103, "Marseille", "Marseille", "France", base + timedelta(days=4), 5,
                        "Vieux-Port, Notre-Dame de la Garde."),
        make_step_dict(104, "Barcelone", "Barcelone", "Espagne", base + timedelta(days=6), 6,
                        "Sagrada Familia, Park Guell."),
        make_step_dict(105, "Madrid", "Madrid", "Espagne", base + timedelta(days=8), 5,
                        "Prado, Retiro."),
        make_step_dict(106, "Lisbonne", "Lisbonne", "Portugal", base + timedelta(days=10), 5,
                        "Alfama, Belem."),
        make_step_dict(107, "Porto", "Porto", "Portugal", base + timedelta(days=12), 5,
                        "Ribeira, Vallee du Douro."),
        make_step_dict(108, "Rome", "Rome", "Italie", base + timedelta(days=14), 5,
                        "Colisee, Vatican."),
        make_step_dict(109, "Florence", "Florence", "Italie", base + timedelta(days=16), 4,
                        "Uffizi, Duomo."),
        make_step_dict(110, "Venise", "Venise", "Italie", base + timedelta(days=18), 4,
                        "Place Saint-Marc, gondoles."),
    ]
    write_trip(folder, "Tour d'Europe 2024", steps, base, base + timedelta(days=20))
    make_photo(folder / "cover.jpg", "COVER", 999, w=400, h=300)


def gen_vide():
    """T-047 : dossier vide (pas de trip.json)."""
    folder = INPUTS / "input_vide"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / ".gitkeep").write_text("Dossier volontairement sans trip.json.\n",
                                       encoding="utf-8")


def gen_trip_vide():
    """T-048 : trip.json structurellement valide mais minimal."""
    folder = INPUTS / "input_trip_vide"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "trip.json").write_text(
        json.dumps({
            "name": "",
            "start_date": 0,
            "end_date": 0,
            "cover_photo_path": "",
            "all_steps": [],
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def gen_trip_malforme():
    """T-049 : trip.json JSON invalide."""
    folder = INPUTS / "input_trip_malforme"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "trip.json").write_text(
        '{ "name": "broken trip,\n  "all_steps": [{\n  // syntaxe cassee\n',
        encoding="utf-8",
    )


def gen_trip_zero_steps():
    """T-050 : trip.json valide avec all_steps=[]."""
    folder = INPUTS / "input_trip_zero_steps"
    folder.mkdir(parents=True, exist_ok=True)
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    (folder / "trip.json").write_text(
        json.dumps({
            "name": "Voyage planifie",
            "start_date": base.timestamp(),
            "end_date": (base + timedelta(days=7)).timestamp(),
            "cover_photo_path": "",
            "all_steps": [],
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def gen_photos_manquantes():
    """T-051/T-052 : trip.json reference 10 photos, 5 manquent."""
    folder = INPUTS / "input_photos_manquantes"
    base = datetime(2024, 4, 1, tzinfo=timezone.utc)
    steps = [
        make_step_dict(201, "Brest", "Brest", "France", base, 10,
                        "Photos volontairement incompletes."),
    ]
    write_trip(folder, "Test photos manquantes", steps, base, base + timedelta(days=1))
    # Supprime 5 photos sur 10
    step_folder = folder / f"{_clean('Brest')}_201" / "photos"
    for i in range(5, 10):
        f = step_folder / f"photo_{i:03d}.jpg"
        if f.exists():
            f.unlink()


def gen_volumineux():
    """T-053 : 200 etapes x 5 photos petites = 1000 photos."""
    folder = INPUTS / "input_volumineux"
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    steps = []
    for i in range(200):
        steps.append(make_step_dict(
            1000 + i, f"Etape {i + 1}", f"Ville {i + 1}", "Pays",
            base + timedelta(days=i // 4, hours=(i % 4) * 6), 5,
            f"Description automatique de l'etape {i + 1}.",
        ))
    write_trip(folder, "Stress test 200 etapes", steps, base, base + timedelta(days=50))


def gen_caracteres_speciaux():
    """T-054 : titres avec é, à, °, μ, Ω, emoji."""
    folder = INPUTS / "input_caracteres_speciaux"
    base = datetime(2024, 6, 1, tzinfo=timezone.utc)
    steps = [
        make_step_dict(301, "Île de Ré", "Île de Ré", "France", base, 3,
                        "Plage à 25°C, vent μ-fort, force ±2 nœuds."),
        make_step_dict(302, "Forêt Noire", "Forêt Noire", "Allemagne",
                        base + timedelta(days=2), 3,
                        "Symboles I&C : Ω, μ, ±, °, ∞."),
        make_step_dict(303, "Vacances 🌴", "Plage tropicale", "Costa Rica",
                        base + timedelta(days=4), 3,
                        "Soleil ☀️ et palmiers 🌴 - 30°C."),
    ]
    write_trip(folder, "Voyage été 2024 — Île & forêt 🌴", steps, base, base + timedelta(days=6))


def gen_japonais():
    """T-055 : titres japonais (kanji + katakana)."""
    folder = INPUTS / "input_japonais"
    base = datetime(2024, 4, 1, tzinfo=timezone.utc)
    steps = [
        make_step_dict(401, "東京", "東京", "日本", base, 3, "東京タワー、渋谷、新宿。"),
        make_step_dict(402, "京都", "京都", "日本", base + timedelta(days=3), 3,
                        "金閣寺、嵐山、清水寺。"),
        make_step_dict(403, "大阪", "大阪", "日本", base + timedelta(days=5), 3,
                        "大阪城、道頓堀。"),
    ]
    write_trip(folder, "日本旅行 2024", steps, base, base + timedelta(days=7))


def gen_thai():
    """T-056 : titres thai."""
    folder = INPUTS / "input_thai"
    base = datetime(2024, 5, 1, tzinfo=timezone.utc)
    steps = [
        make_step_dict(501, "กรุงเทพ", "กรุงเทพมหานคร", "ประเทศไทย", base, 3,
                        "วัดพระแก้ว, พระบรมมหาราชวัง."),
        make_step_dict(502, "เชียงใหม่", "เชียงใหม่", "ประเทศไทย",
                        base + timedelta(days=3), 3, "ดอยสุเทพ, วัดเจดีย์หลวง."),
    ]
    write_trip(folder, "การเดินทางในประเทศไทย 2024", steps, base, base + timedelta(days=5))


def gen_arabe():
    """T-057 : titres arabes (RTL)."""
    folder = INPUTS / "input_arabe"
    base = datetime(2024, 7, 1, tzinfo=timezone.utc)
    steps = [
        make_step_dict(601, "القاهرة", "القاهرة", "مصر", base, 3,
                        "الأهرامات، أبو الهول."),
        make_step_dict(602, "مراكش", "مراكش", "المغرب", base + timedelta(days=3), 3,
                        "ساحة جامع الفناء."),
    ]
    write_trip(folder, "رحلة عبر شمال أفريقيا 2024", steps, base, base + timedelta(days=5))


def gen_photos_raw():
    """T-058 : 1 NEF + 1 CR2 + 1 DNG.

    ATTENTION (Lot J) : Les fichiers generes sont des PLACEHOLDERS OCTETS
    ALEATOIRES. rawpy.imread() ne pourra PAS les decoder et echouera ; ce
    test valide uniquement la *gestion d'erreur* d'AutoBook face a un format
    RAW, pas le *decodage reel*.

    Pour un test fonctionnel reel : remplacer manuellement les .nef/.cr2/.dng
    par 1 vrai fichier de chaque format (≤ 1 Mo recommande pour rester leger).
    Le README de la campagne (test/rapport_qualification.md §2.3) le signale.
    """
    folder = INPUTS / "input_photos_raw"
    base = datetime(2024, 8, 1, tzinfo=timezone.utc)
    steps = [
        make_step_dict(701, "Session photo RAW", "Studio Paris", "France", base, 0,
                        "3 fichiers RAW : NEF, CR2, DNG. PLACEHOLDERS octets aleatoires "
                        "- remplacer par de vrais fichiers RAW pour validation reelle."),
    ]
    write_trip(folder, "Test photos RAW", steps, base, base + timedelta(days=1))
    step_dir = folder / f"{_clean('Session photo RAW')}_701" / "photos"
    step_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)
    for ext in (".nef", ".cr2", ".dng"):
        (step_dir / f"raw_test{ext}").write_bytes(bytes(rng.randint(0, 255) for _ in range(2048)))
    # README pour le testeur
    (folder / "README.txt").write_text(
        "Placeholders RAW (octets aleatoires).\n"
        "Pour valider T-058 reellement, remplacer raw_test.nef, .cr2 et .dng\n"
        "par 1 vrai fichier de chaque format dans le dossier 'photos/'.\n",
        encoding="utf-8",
    )


def gen_photos_heic():
    """T-059 : photos HEIC.

    ATTENTION (Lot J) : Placeholders octets aleatoires. pillow_heif ne pourra
    PAS les decoder. Pour un test reel, remplacer les .heic par de vraies
    photos iPhone HEIC. Voir test/rapport_qualification.md §2.3.
    """
    folder = INPUTS / "input_photos_heic"
    base = datetime(2024, 9, 1, tzinfo=timezone.utc)
    steps = [
        make_step_dict(801, "iPhone shots", "Marseille", "France", base, 0,
                        "Photos HEIC PLACEHOLDERS - remplacer par de vrais HEIC iPhone."),
    ]
    write_trip(folder, "Test HEIC", steps, base, base + timedelta(days=1))
    step_dir = folder / f"{_clean('iPhone shots')}_801" / "photos"
    step_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(43)
    for i in range(3):
        (step_dir / f"IMG_{1000+i}.heic").write_bytes(bytes(rng.randint(0, 255) for _ in range(2048)))
    (folder / "README.txt").write_text(
        "Placeholders HEIC (octets aleatoires).\n"
        "Pour valider T-059 reellement, remplacer IMG_1000.heic, IMG_1001.heic,\n"
        "IMG_1002.heic par de vraies photos iPhone (≤ 1 Mo chacune).\n",
        encoding="utf-8",
    )


def gen_chemin_avec_espaces():
    """T-060 : dossier 'Mon voyage 2026 — île'."""
    folder = INPUTS / "Mon voyage 2026 — île"
    base = datetime(2024, 10, 1, tzinfo=timezone.utc)
    steps = [
        make_step_dict(901, "Étape avec espace", "Saint-Étienne", "France", base, 3,
                        "Chemin parent avec espaces et accents."),
    ]
    write_trip(folder, "Voyage chemin special", steps, base, base + timedelta(days=2))


def gen_trip_corrupt():
    """T-097 : trip.json binaire."""
    folder = INPUTS / "input_trip_corrupt"
    folder.mkdir(parents=True, exist_ok=True)
    # Bytes binaires : entete PNG truque
    (folder / "trip.json").write_bytes(
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x10\x00\x00\x00\x10"
        b"\x08\x06\x00\x00\x00\x1f\xf3\xffa\x00\x00\x00\x1aIDAT" + bytes(range(40))
    )


# ====================== ENTREE PRINCIPALE ======================

ALL_GENERATORS = [
    ("input_nominal",          gen_nominal),
    ("input_vide",             gen_vide),
    ("input_trip_vide",        gen_trip_vide),
    ("input_trip_malforme",    gen_trip_malforme),
    ("input_trip_zero_steps",  gen_trip_zero_steps),
    ("input_photos_manquantes", gen_photos_manquantes),
    ("input_volumineux",       gen_volumineux),
    ("input_caracteres_speciaux", gen_caracteres_speciaux),
    ("input_japonais",         gen_japonais),
    ("input_thai",             gen_thai),
    ("input_arabe",            gen_arabe),
    ("input_photos_raw",       gen_photos_raw),
    ("input_photos_heic",      gen_photos_heic),
    ("Mon voyage 2026 — île",  gen_chemin_avec_espaces),
    ("input_trip_corrupt",     gen_trip_corrupt),
]


def main():
    INPUTS.mkdir(parents=True, exist_ok=True)
    print(f"Generation des inputs dans : {INPUTS}\n")
    for name, fn in ALL_GENERATORS:
        try:
            fn()
            target = INPUTS / name
            n_files = sum(1 for _ in target.rglob("*") if _.is_file()) if target.exists() else 0
            size_mb = sum(f.stat().st_size for f in target.rglob("*") if f.is_file()) / 1024 / 1024
            print(f"  OK  {name:36s} {n_files:4d} fichiers / {size_mb:6.2f} Mo")
        except Exception as exc:
            print(f"  ERR {name:36s} {exc}")
    print("\nTermine.")


if __name__ == "__main__":
    main()
