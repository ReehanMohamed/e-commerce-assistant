"""Product and Category API endpoints."""

from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from app.database.session import MongoSession

from app.database.session import get_db
from app.models.user import User
from app.repositories.product_repository import ProductRepository
from app.schemas.product import (
    CategoryCreateRequest,
    CategoryResponse,
    ProductCreateRequest,
    ProductResponse,
    ProductUpdateRequest,
)
from app.security.dependencies import require_admin
from app.services.product_service import ProductService
from app.services.product_image_storage import (
    MAX_PRODUCT_IMAGE_SIZE,
    delete_product_image,
    detect_image_extension,
    get_product_image_path,
    save_product_image,
)

router = APIRouter(tags=["Products & Categories"])


@router.get("/api/categories", response_model=list[CategoryResponse])
def list_categories(db: MongoSession = Depends(get_db)) -> list[CategoryResponse]:
    return ProductService(db).list_categories()


@router.post("/api/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreateRequest,
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> CategoryResponse:
    return ProductService(db).create_category(payload)


@router.get("/api/products", response_model=list[ProductResponse])
def list_products(
    query: Optional[str] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    category: Optional[str] = Query(default=None),
    brand: Optional[str] = Query(default=None),
    min_price: Optional[Decimal] = Query(default=None, ge=0),
    max_price: Optional[Decimal] = Query(default=None, ge=0),
    min_ram_gb: Optional[int] = Query(default=None, ge=1),
    in_stock_only: bool = Query(default=False),
    db: MongoSession = Depends(get_db),
) -> list[ProductResponse]:
    return ProductService(db).list_products(
        query=query,
        category_id=category_id,
        category_name=category,
        brand=brand,
        min_price=min_price,
        max_price=max_price,
        min_ram_gb=min_ram_gb,
        in_stock_only=in_stock_only,
    )


@router.get("/api/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: MongoSession = Depends(get_db)) -> ProductResponse:
    return ProductService(db).get_product(product_id)


@router.post("/api/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreateRequest,
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> ProductResponse:
    return ProductService(db).create_product(payload)


@router.put("/api/products/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    payload: ProductUpdateRequest,
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> ProductResponse:
    return ProductService(db).update_product(product_id, payload)


@router.delete("/api/products/{product_id}", response_model=ProductResponse)
def delete_product(
    product_id: int,
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> ProductResponse:
    return ProductService(db).deactivate_product(product_id)


@router.post(
    "/api/products/{product_id}/image",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def upload_product_image(
    product_id: int,
    file: UploadFile = File(...),
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> None:
    product = ProductRepository(db).get_product(product_id, include_inactive=True)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product was not found")

    image_data = await file.read(MAX_PRODUCT_IMAGE_SIZE + 1)
    if len(image_data) > MAX_PRODUCT_IMAGE_SIZE:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Image must be 5 MB or smaller")

    extension = detect_image_extension(image_data)
    if extension is None:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Upload a valid JPEG, PNG, or WebP image")

    old_image_key = product.image_key
    old_image_extension = product.image_extension
    image_key = save_product_image(image_data, extension)
    product.image_key = image_key
    product.image_extension = extension
    try:
        db.commit()
    except Exception:
        delete_product_image(image_key, extension)
        raise

    if old_image_key and old_image_extension:
        delete_product_image(old_image_key, old_image_extension)


@router.get("/api/products/{product_id}/image")
def get_product_image(product_id: int, db: MongoSession = Depends(get_db)) -> FileResponse:
    product = ProductRepository(db).get_product(product_id, include_inactive=True)
    if product is None or not product.image_key or not product.image_extension:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product image was not found")

    image_path = get_product_image_path(product.image_key, product.image_extension)
    if not image_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product image was not found")
    media_type = {
        "jpg": "image/jpeg",
        "png": "image/png",
        "webp": "image/webp",
    }[product.image_extension]
    return FileResponse(image_path, media_type=media_type)
