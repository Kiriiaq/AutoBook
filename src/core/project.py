"""Gestion d'une bibliotheque de projets AutoBook.

Un BookProject capture l'ensemble des parametres necessaires a la
generation d'un album : source, sortie, theme, mise en page, typo, etc.

ProjectLibrary persiste une liste de projets dans
~/.autobook/projects.json et fournit l'API CRUD + iteration pour la
generation en lot.

Usage typique :

    lib = ProjectLibrary.load()
    lib.add(BookProject(name="Voyage Bangkok",
                         source_dir="C:/photos/bangkok",
                         output_path="C:/output/bangkok.pdf",
                         settings={...}))
    lib.save()
    for project in lib.iter():
        generate(project)
"""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Iterator, List, Optional

logger = logging.getLogger(__name__)


def _default_library_path() -> Path:
    return Path.home() / ".autobook" / "projects.json"


@dataclass
class BookProject:
    """Description complete d'un projet d'album.

    `settings` est un dict serialisable contenant tous les parametres
    de l'IHM (page_format, theme_name, photos_per_page, etc.). On
    stocke en dict plutot qu'en Settings pour decoupler la persistance
    de la classe Settings (qui evolue souvent).
    """

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    name: str = "Nouveau projet"
    source_dir: str = ""
    output_path: str = ""
    template: str = "Voyage"
    settings: dict = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    last_status: str = "pending"  # pending | done | error
    last_error: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "BookProject":
        # Filtre les cles inconnues pour la retro-compatibilite
        valid = {k: v for k, v in data.items() if k in cls.__annotations__}
        return cls(**valid)

    def touch(self) -> None:
        self.updated_at = datetime.now().isoformat(timespec="seconds")

    def is_ready(self) -> bool:
        if not self.source_dir:
            return False
        src = Path(self.source_dir)
        if not src.exists() or not (src / "trip.json").exists():
            return False
        if not self.output_path:
            return False
        return True

    def display_subtitle(self) -> str:
        """Texte secondaire pour l'affichage dans la liste."""
        src_name = Path(self.source_dir).name if self.source_dir else "(aucune source)"
        out_name = Path(self.output_path).name if self.output_path else "(aucune sortie)"
        return f"{src_name} -> {out_name}"


class ProjectLibrary:
    """Conteneur persistant de BookProject.

    Format JSON :
        {
            "version": 1,
            "current_id": "abc123",
            "projects": [ {...}, {...} ]
        }
    """

    VERSION = 1

    def __init__(self,
                 projects: Optional[List[BookProject]] = None,
                 current_id: Optional[str] = None,
                 path: Optional[Path] = None):
        self.projects: List[BookProject] = list(projects or [])
        self.current_id: Optional[str] = current_id
        self.path: Path = path or _default_library_path()

    # ----- Persistence --------------------------------------------------

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "ProjectLibrary":
        p = path or _default_library_path()
        if not p.exists():
            return cls(path=p)
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            projs = [BookProject.from_dict(d) for d in data.get("projects", [])]
            return cls(
                projects=projs,
                current_id=data.get("current_id"),
                path=p,
            )
        except Exception as exc:
            logger.warning("Cannot load project library: %s", exc)
            return cls(path=p)

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "version": self.VERSION,
                "current_id": self.current_id,
                "projects": [p.to_dict() for p in self.projects],
            }
            self.path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception:
            logger.exception("Cannot save project library")

    # ----- CRUD ---------------------------------------------------------

    def add(self, project: BookProject) -> BookProject:
        if not project.id:
            project.id = uuid.uuid4().hex[:12]
        project.touch()
        self.projects.append(project)
        if self.current_id is None:
            self.current_id = project.id
        return project

    def remove(self, project_id: str) -> bool:
        before = len(self.projects)
        self.projects = [p for p in self.projects if p.id != project_id]
        if self.current_id == project_id:
            self.current_id = self.projects[0].id if self.projects else None
        return len(self.projects) < before

    def duplicate(self, project_id: str) -> Optional[BookProject]:
        src = self.get(project_id)
        if src is None:
            return None
        copy = BookProject.from_dict(src.to_dict())
        copy.id = uuid.uuid4().hex[:12]
        copy.name = f"{src.name} (copie)"
        copy.created_at = datetime.now().isoformat(timespec="seconds")
        copy.touch()
        copy.last_status = "pending"
        copy.last_error = ""
        self.projects.append(copy)
        return copy

    def get(self, project_id: str) -> Optional[BookProject]:
        for p in self.projects:
            if p.id == project_id:
                return p
        return None

    def update(self, project: BookProject) -> None:
        for i, p in enumerate(self.projects):
            if p.id == project.id:
                project.touch()
                self.projects[i] = project
                return
        # Pas trouve : on l'ajoute
        self.add(project)

    def set_current(self, project_id: Optional[str]) -> None:
        if project_id is None or self.get(project_id) is not None:
            self.current_id = project_id

    def current(self) -> Optional[BookProject]:
        if self.current_id is None:
            return None
        return self.get(self.current_id)

    # ----- Iteration ----------------------------------------------------

    def __len__(self) -> int:
        return len(self.projects)

    def __iter__(self) -> Iterator[BookProject]:
        return iter(self.projects)

    def ready_projects(self) -> List[BookProject]:
        return [p for p in self.projects if p.is_ready()]
