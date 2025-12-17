"""
Module de cache pour les conversions d'images.
"""

import os
import hashlib
import tempfile
from pathlib import Path
from typing import Optional
from PIL import Image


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
            print(f"Erreur de sauvegarde en cache: {e}")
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

        # Convertir et mettre en cache
        try:
            image = Image.open(image_path)
            cached_path = self.save_to_cache(image, image_path, quality)
            return cached_path if cached_path else image_path
        except Exception as e:
            print(f"Erreur de conversion: {e}")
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
