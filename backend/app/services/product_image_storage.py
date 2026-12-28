"""Local storage helpers for uploaded product images."""

from pathlib import Path
from uuid import uuid4

PRODUCT_IMAGE_DIRECTORY = Path(__file__).resolve().parents[2] / "product_images"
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


def get_product_image_path(image_key: str, extension: str) -> Path:
    if len(image_key) != 32 or any(char not in "0123456789abcdef" for char in image_key):
        raise ValueError("Invalid product image key")
    if extension not in IMAGE_EXTENSIONS:
        raise ValueError("Invalid product image extension")
    return PRODUCT_IMAGE_DIRECTORY / f"{image_key}.{extension}"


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
