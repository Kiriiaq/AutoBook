"""
Module de cache pour les conversions d'images.
"""

import hashlib
import logging
import os
import tempfile
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image

logger = logging.getLogger(__name__)

# Validation constants
MIN_IMAGE_SIZE = 100  # Minimum 100 bytes
MAX_IMAGE_SIZE = 100 * 1024 * 1024  # Maximum 100 MB
IMAGE_SIGNATURES = {
    b'\x89PNG\r\n\x1a\n': 'PNG',
    b'\xff\xd8\xff': 'JPEG',
    b'GIF87a': 'GIF',
    b'GIF89a': 'GIF',
    b'BM': 'BMP',
    b'RIFF': 'WEBP',
    b'II*\x00': 'TIFF',
    b'MM\x00*': 'TIFF',
}


class ImageValidationError(Exception):
    """Exception for image validation failures."""
    pass


def validate_image(image_path: Path) -> Tuple[bool, Optional[str]]:
    """
    Validate an image file.

    Args:
        image_path: Path to image

    Returns:
        (is_valid, error_message)
    """
    # Check existence
    if not image_path.exists():
        return False, f"Image not found: {image_path}"

    # Check read permission
    if not os.access(image_path, os.R_OK):
        return False, f"Permission denied: {image_path}"

    # Check file size
    try:
        size = image_path.stat().st_size
    except Exception as e:
        return False, f"Cannot read file: {e}"

    if size < MIN_IMAGE_SIZE:
        return False, f"Image too small ({size} bytes)"

    if size > MAX_IMAGE_SIZE:
        return False, f"Image too large ({size / 1024 / 1024:.1f} MB)"

    # Check magic bytes
    try:
        with open(image_path, 'rb') as f:
            header = f.read(16)

        valid_sig = False
        for sig in IMAGE_SIGNATURES:
            if header.startswith(sig):
                valid_sig = True
                break

        if not valid_sig:
            return False, "Invalid image format (corrupted)"
    except Exception as e:
        return False, f"Cannot validate image: {e}"

    # Try to open with PIL
    try:
        with Image.open(image_path) as img:
            if img.width == 0 or img.height == 0:
                return False, "Image has zero dimensions"
    except Exception as e:
        return False, f"Cannot open image: {e}"

    return True, None


class ImageCache:
    """Gestionnaire de cache pour les conversions d'images."""

    def __init__(self, cache_dir: Optional[Path] = None, enabled: bool = True):
        """
        Initialise le cache d'images.

        Args:
            cache_dir: Répertoire de cache (par défaut: temp/album_cache)
            enabled: Active ou désactive le cache
        """
        self.enabled = enabled
        if cache_dir is None:
            cache_dir = Path(tempfile.gettempdir()) / "album_maker_cache"

        self.cache_dir = cache_dir

        if self.enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get_cache_path(self, image_path: Path) -> Optional[Path]:
        """
        Retourne le chemin du fichier en cache pour une image.

        Args:
            image_path: Chemin de l'image source

        Returns:
            Chemin du fichier en cache ou None si pas en cache
        """
        if not self.enabled:
            return None

        try:
            file_stat = image_path.stat()
            cache_key = f"{image_path}_{file_stat.st_mtime}_{file_stat.st_size}"
            file_hash = hashlib.md5(cache_key.encode()).hexdigest()
            cache_path = self.cache_dir / f"{file_hash}.jpg"

            if cache_path.exists():
                return cache_path
        except Exception:
            pass

        return None

    def save_to_cache(self, image: Image.Image, image_path: Path, quality: int = 85) -> Optional[Path]:
        """
        Sauvegarde une image dans le cache.

        Args:
            image: Image PIL à sauvegarder
            image_path: Chemin de l'image source
            quality: Qualité JPEG (1-100)

        Returns:
            Chemin du fichier en cache ou None en cas d'erreur
        """
        if not self.enabled:
            return None

        try:
            file_stat = image_path.stat()
            cache_key = f"{image_path}_{file_stat.st_mtime}_{file_stat.st_size}"
            file_hash = hashlib.md5(cache_key.encode()).hexdigest()
            cache_path = self.cache_dir / f"{file_hash}.jpg"

            # Convertir en RGB si nécessaire
            if image.mode in ('RGBA', 'LA', 'P'):
                rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'P':
                    image = image.convert('RGBA')
                rgb_image.paste(image, mask=image.split()[-1] if image.mode in ('RGBA', 'LA') else None)
                image = rgb_image

            # Sauvegarder en JPEG
            image.save(cache_path, 'JPEG', quality=quality, optimize=True)
            return cache_path

        except Exception as e:
            logger.error(f"Erreur de sauvegarde en cache: {e}")
            return None

    def convert_to_jpeg_cached(self, image_path: Path, quality: int = 85) -> Optional[Path]:
        """
        Convertit une image en JPEG avec mise en cache.

        Args:
            image_path: Chemin de l'image source
            quality: Qualité JPEG (1-100)

        Returns:
            Chemin du fichier JPEG (en cache ou temporaire)
        """
        # Vérifier le cache
        cache_path = self.get_cache_path(image_path)
        if cache_path:
            return cache_path

        # Validate image first
        is_valid, error = validate_image(image_path)
        if not is_valid:
            logger.warning(f"Image invalide: {error}")
            return None

        # Convertir et mettre en cache
        try:
            image = Image.open(image_path)
            cached_path = self.save_to_cache(image, image_path, quality)
            return cached_path if cached_path else image_path
        except Exception as e:
            logger.error(f"Erreur de conversion: {e}")
            return None

    def clear_cache(self) -> int:
        """
        Vide le cache.

        Returns:
            Nombre de fichiers supprimés
        """
        if not self.enabled or not self.cache_dir.exists():
            return 0

        count = 0
        for cache_file in self.cache_dir.glob("*.jpg"):
            try:
                cache_file.unlink()
                count += 1
            except Exception:
                pass

        return count

    def get_cache_size(self) -> int:
        """
        Retourne la taille du cache en octets.

        Returns:
            Taille totale du cache
        """
        if not self.enabled or not self.cache_dir.exists():
            return 0

        total_size = 0
        for cache_file in self.cache_dir.glob("*.jpg"):
            try:
                total_size += cache_file.stat().st_size
            except Exception:
                pass

        return total_size

    def format_size(self, size_bytes: int) -> str:
        """
        Formate une taille en octets en format lisible.

        Args:
            size_bytes: Taille en octets

        Returns:
            Taille formatée (ex: "1.5 MB")
        """
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
