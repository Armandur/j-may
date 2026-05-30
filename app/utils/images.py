"""Bildhantering för fordonsbilder: skala ner och spara som JPEG."""

import io

from loguru import logger
from PIL import Image, ImageOps

from app.config import settings

_MAX_SIDE = 1280
_VEHICLE_DIR = "vehicles"


def _vehicle_dir():
    d = settings.uploads_path / _VEHICLE_DIR
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_vehicle_image(raw: bytes, vehicle_id: int) -> str | None:
    """Spara en uppladdad bild för en bil. Skalas ner till max 1280px och
    sparas som JPEG. Returnerar filnamnet, eller None om bilden inte gick
    att läsa."""
    try:
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img)  # respektera EXIF-rotation
        img = img.convert("RGB")
    except Exception as e:
        logger.warning("Kunde inte läsa fordonsbild: {}", e)
        return None

    img.thumbnail((_MAX_SIDE, _MAX_SIDE))
    filename = f"vehicle_{vehicle_id}.jpg"
    img.save(_vehicle_dir() / filename, "JPEG", quality=85)
    return filename


def delete_vehicle_image(filename: str | None) -> None:
    if not filename:
        return
    path = _vehicle_dir() / filename
    if path.exists():
        path.unlink()
