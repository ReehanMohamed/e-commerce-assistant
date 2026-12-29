from app.services import product_image_storage


def test_migrate_legacy_product_images(tmp_path, monkeypatch) -> None:
    legacy_directory = tmp_path / "legacy"
    current_directory = tmp_path / "current"
    legacy_directory.mkdir()
    image_key = "a" * 32
    image_data = b"\x89PNG\r\n\x1a\nlegacy-image"
    (legacy_directory / f"{image_key}.png").write_bytes(image_data)

    monkeypatch.setattr(product_image_storage, "LEGACY_PRODUCT_IMAGE_DIRECTORY", legacy_directory)
    monkeypatch.setattr(product_image_storage, "PRODUCT_IMAGE_DIRECTORY", current_directory)

    product_image_storage.migrate_legacy_product_images()

    assert (current_directory / f"{image_key}.png").read_bytes() == image_data
    assert product_image_storage.get_product_image_path(image_key, "png") == current_directory / f"{image_key}.png"
