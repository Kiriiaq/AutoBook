"""
Modèles de données pour les voyages et étapes Polarsteps.

Ce module contient les classes de données qui représentent la structure
des informations de voyage extraites des fichiers JSON Polarsteps.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional


@dataclass
class Location:
    """Localisation trackée par l'appareil de suivi."""
    lat: float
    lon: float
    time: datetime

    @classmethod
    def from_json(cls, data: dict) -> 'Location':
        """Crée une instance à partir de données JSON."""
        from ..utils.date_utils import parse_date
        return Location(
            lat=data["lat"],
            lon=data["lon"],
            time=parse_date(data["time"])
        )


@dataclass
class StepLocation:
    """Localisation associée à une étape."""
    lat: float
    lon: float
    name: str
    country: str

    @classmethod
    def from_json(cls, data: dict) -> 'StepLocation':
        """Crée une instance à partir de données JSON."""
        return StepLocation(
            lat=data["lat"],
            lon=data["lon"],
            name=data["name"],
            country=data["detail"],
        )


@dataclass
class Follower:
    """Abonné pouvant laisser des commentaires."""
    user_id: str
    username: str
    first_name: str
    last_name: str

    @classmethod
    def from_json(cls, data: dict) -> 'Follower':
        """Crée une instance à partir de données JSON."""
        return Follower(
            user_id=data["id"],
            username=data["username"],
            first_name=data["first_name"],
            last_name=data["last_name"],
        )

    @property
    def name(self) -> str:
        """Nom complet de l'abonné."""
        return f"{self.first_name} {self.last_name}"


@dataclass
class StepComment:
    """Commentaire associé à une étape."""
    comment_id: str
    text: str
    date: datetime
    follower: Follower

    @classmethod
    def from_json(cls, data: dict) -> 'StepComment':
        """Crée une instance à partir de données JSON."""
        from ..utils.date_utils import parse_date

        comment_text = data["text"]
        if comment_text and isinstance(comment_text, str):
            comment_text = comment_text.replace('\n\n\n', '\n\n')

        return StepComment(
            comment_id=data["id"],
            text=comment_text,
            date=parse_date(data["creation_time"]),
            follower=Follower.from_json(data["user"]),
        )


@dataclass
class Step:
    """Étape d'un voyage Polarsteps."""
    step_id: str
    name: str
    description: str
    location: StepLocation
    date: date
    photos: List[Path] = field(default_factory=list)
    videos: List[Path] = field(default_factory=list)
    comments: List[StepComment] = field(default_factory=list)
    uuid: str = ""
    input_folder: Optional[Path] = None

    logger = logging.getLogger(__name__)

    @classmethod
    def from_json(cls, data: dict, input_folder: Optional[Path] = None) -> 'Step':
        """Crée une instance à partir de données JSON."""
        from ..utils.date_utils import parse_date

        description = data["description"]
        if description and isinstance(description, str):
            description = description.replace('\n\n\n', '\n\n')

        step = Step(
            step_id=data["id"],
            name=data["name"] or data["display_name"],
            description=description,
            location=StepLocation.from_json(data["location"]),
            date=parse_date(data["start_time"]),
            uuid=data["uuid"],
            input_folder=input_folder
        )

        # B-09 (Lot B audit) : charger les commentaires presents dans
        # trip.json. Avant, ils n'etaient jamais lus (l'enrichisseur API
        # n'etant jamais appele), rendant l'option "Afficher les
        # commentaires" inoperante. Un commentaire illisible est ignore
        # sans bloquer le chargement de l'etape.
        for raw_comment in (data.get("comments") or []):
            try:
                step.comments.append(StepComment.from_json(raw_comment))
            except Exception:
                step.logger.debug(
                    "Commentaire illisible ignore (etape %s)", step.step_id
                )

        step.load_media()
        return step

    def load_media(self) -> None:
        """Charge les photos et vidéos de l'étape."""
        if not self.input_folder:
            return


        self.photos = []
        self.videos = []
        found_media = False

        strategies = [
            self._try_name_id_format,
            self._try_location_id_format,
            self._try_location_uuid_format,
            self._try_uuid_only_format,
            self._try_search_by_id
        ]

        for strategy in strategies:
            if strategy():
                found_media = True
                break

        if not found_media:
            self.logger.warning(
                f"❌ Aucun média trouvé pour l'étape {self.name} "
                f"(ID: {self.step_id}, Lieu: {self.location.name}, UUID: {self.uuid})"
            )

    def _try_name_id_format(self) -> bool:
        """Stratégie 1: Format name_id."""
        from ..utils.path_utils import clean_folder_name
        folder_name = clean_folder_name(self.name)
        step_folder_name = f"{folder_name}_{self.step_id}"
        return self._load_media_from_folder(self.input_folder / step_folder_name)

    def _try_location_id_format(self) -> bool:
        """Stratégie 2: Format location-name_step-id."""
        from ..utils.path_utils import clean_folder_name
        location_name = clean_folder_name(self.location.name)
        location_id_folder = f"{location_name}_{self.step_id}"
        self.logger.info(f"⚠️ Tentative avec le format location-name_step-id: {location_id_folder}")
        return self._load_media_from_folder(self.input_folder / location_id_folder)

    def _try_location_uuid_format(self) -> bool:
        """Stratégie 3: Format location-name_uuid."""
        from ..utils.path_utils import clean_folder_name
        location_name = clean_folder_name(self.location.name)
        location_uuid_folder = f"{location_name}_{self.uuid}"
        self.logger.info(f"⚠️ Tentative avec le format location-name_uuid: {location_uuid_folder}")
        return self._load_media_from_folder(self.input_folder / location_uuid_folder)

    def _try_uuid_only_format(self) -> bool:
        """Stratégie 4: UUID seul."""
        uuid_folder = f"{self.uuid}"
        self.logger.info(f"⚠️ Tentative avec UUID seul: {uuid_folder}")
        return self._load_media_from_folder(self.input_folder / uuid_folder)

    def _try_search_by_id(self) -> bool:
        """Stratégie 5: Recherche de dossiers contenant l'ID.

        B-26 audit : l'ID doit apparaître comme segment entier (borné par
        des non-chiffres), sinon l'étape 101 matcherait aussi le dossier
        "etape-1_1010" et les photos seraient affectées à la mauvaise étape.
        """
        self.logger.info(f"⚠️ Tentative de recherche de dossiers contenant l'ID: {self.step_id}")
        id_pattern = re.compile(
            rf"(^|[^0-9]){re.escape(str(self.step_id))}([^0-9]|$)"
        )
        potential_folders = [
            f for f in self.input_folder.glob(f"*{self.step_id}*")
            if f.is_dir() and id_pattern.search(f.name)
        ]

        for folder in potential_folders:
            if self._load_media_from_folder(folder):
                self.logger.info(f"✅ Médias trouvés dans le dossier: {folder.name}")
                return True
        return False

    def _load_media_from_folder(self, folder_path: Path) -> bool:
        """Charge les médias depuis un dossier spécifique."""
        if not folder_path.exists() or not folder_path.is_dir():
            return False

        found = False

        photos_path = folder_path / "photos"
        if photos_path.exists():
            photo_files = list(photos_path.glob("*.jpg"))
            if photo_files:
                self.photos.extend(photo_files)
                found = True

        videos_path = folder_path / "videos"
        if videos_path.exists():
            video_files = list(videos_path.glob("*.*"))
            if video_files:
                self.videos.extend(video_files)
                found = True

        return found


@dataclass
class Trip:
    """Voyage Polarsteps."""
    name: str
    start_date: datetime
    end_date: datetime
    cover_photo_path: str
    steps: List[Step]
    input_folder: Optional[Path] = None

    @classmethod
    def from_json(cls, data: dict, input_folder: Optional[Path] = None) -> 'Trip':
        """Crée une instance à partir de données JSON."""
        from ..utils.date_utils import parse_date

        return Trip(
            name=data["name"],
            start_date=parse_date(data.get("start_date")),
            end_date=parse_date(data.get("end_date")),
            cover_photo_path=data.get("cover_photo_path", ""),
            steps=[Step.from_json(step, input_folder) for step in data.get("all_steps", [])],
            input_folder=input_folder
        )
