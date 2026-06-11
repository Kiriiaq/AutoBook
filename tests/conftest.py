"""Pytest configuration and fixtures for AutoBook."""
import shutil
import tempfile
from pathlib import Path

import pytest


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
