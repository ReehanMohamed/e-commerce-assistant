"""Local storage helpers for uploaded product images."""

from pathlib import Path
import shutil
from uuid import uuid4

PRODUCT_IMAGE_DIRECTORY = Path(__file__).resolve().parents[2] / "product_images"
LEGACY_PRODUCT_IMAGE_DIRECTORY = Path(__file__).resolve().parents[1] / "product_images"
MAX_PRODUCT_IMAGE_SIZE = 5 * 1024 * 1024
IMAGE_EXTENSIONS = {"jpg", "png", "webp"}


def detect_image_extension(image_data: bytes) -> str | None:
    if image_data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if image_data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(image_data) >= 12 and image_data[:4] == b"RIFF" and image_data[8:12] == b"WEBP":
        return "webp"
    return None


def _product_image_filename(image_key: str, extension: str) -> str:
    if len(image_key) != 32 or any(char not in "0123456789abcdef" for char in image_key):
        raise ValueError("Invalid product image key")
    if extension not in IMAGE_EXTENSIONS:
        raise ValueError("Invalid product image extension")
    return f"{image_key}.{extension}"


def get_product_image_path(image_key: str, extension: str) -> Path:
    filename = _product_image_filename(image_key, extension)
    path = PRODUCT_IMAGE_DIRECTORY / filename
    legacy_path = LEGACY_PRODUCT_IMAGE_DIRECTORY / filename
    return path if path.is_file() or not legacy_path.is_file() else legacy_path


def migrate_legacy_product_images() -> None:
    if not LEGACY_PRODUCT_IMAGE_DIRECTORY.is_dir():
        return

    legacy_images = [
        path
        for path in LEGACY_PRODUCT_IMAGE_DIRECTORY.iterdir()
        if path.is_file() and path.suffix.lstrip(".") in IMAGE_EXTENSIONS
    ]
    if not legacy_images:
        return

    PRODUCT_IMAGE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    for legacy_path in legacy_images:
        try:
            filename = _product_image_filename(legacy_path.stem, legacy_path.suffix.lstrip("."))
        except ValueError:
            continue
        destination = PRODUCT_IMAGE_DIRECTORY / filename
        if not destination.exists():
            shutil.copy2(legacy_path, destination)


def save_product_image(image_data: bytes, extension: str) -> str:
    image_key = uuid4().hex
    destination = get_product_image_path(image_key, extension)
    temporary = destination.with_suffix(f".{uuid4().hex}.tmp")
    PRODUCT_IMAGE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    try:
        temporary.write_bytes(image_data)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return image_key


def delete_product_image(image_key: str, extension: str) -> None:
    get_product_image_path(image_key, extension).unlink(missing_ok=True)
