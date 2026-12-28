"""Product, category, inventory, and comparison business logic."""

from decimal import Decimal
import re
from typing import Any, Optional

from app.database.session import MongoSession

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.inventory import Inventory
from app.models.product import Product
from app.repositories.product_repository import ProductRepository
from app.schemas.product import (
    CategoryCreateRequest,
    CategoryResponse,
    InventoryResponse,
    InventoryUpdateRequest,
    ProductCreateRequest,
    ProductResponse,
    ProductUpdateRequest,
)


def _to_product_response(product: Product) -> ProductResponse:
    available = product.inventory.available_quantity if product.inventory else 0
    category_name = product.category.category_name if product.category else "Uncategorized"
    return ProductResponse(
        id=product.id,
        name=product.name,
        description=product.description,
        brand=product.brand,
        category_id=product.category_id,
        category_name=category_name,
        price=product.price,
        specifications=product.specifications or {},
        has_image=bool(product.image_key and product.image_extension),
        is_active=product.is_active,
        available_quantity=available,
        created_at=product.created_at,
        updated_at=product.updated_at,
    )


def _extract_ram_gb(specs: dict[str, Any]) -> Optional[int]:
    if not specs:
        return None
    if isinstance(specs.get("ram_gb"), (int, float)):
        return int(specs["ram_gb"])
    ram_val = specs.get("ram")
    if isinstance(ram_val, str):
        match = re.search(r"(\d+)\s*gb", ram_val, re.IGNORECASE)
        if match:
            return int(match.group(1))
    return None


class ProductService:
    """Deterministic business logic for catalog, inventory, and comparisons."""

    def __init__(self, db: MongoSession):
        self.db = db
        self.repo = ProductRepository(db)

    def list_categories(self) -> list[CategoryResponse]:
        return [CategoryResponse.model_validate(c) for c in self.repo.list_categories()]

    def create_category(self, data: CategoryCreateRequest) -> CategoryResponse:
        if self.repo.get_category_by_name(data.category_name) is not None:
            raise ConflictError(f"Category '{data.category_name}' already exists")
        category = self.repo.create_category(data.category_name, data.description)
        self.db.commit()
        self.db.refresh(category)
        return CategoryResponse.model_validate(category)

    def list_products(
        self,
        *,
        query: Optional[str] = None,
        category_id: Optional[int] = None,
        category_name: Optional[str] = None,
        brand: Optional[str] = None,
        min_price: Optional[Decimal] = None,
        max_price: Optional[Decimal] = None,
        min_ram_gb: Optional[int] = None,
        in_stock_only: bool = False,
        include_inactive: bool = False,
        limit: int = 50,
    ) -> list[ProductResponse]:
        if min_price is not None and max_price is not None and min_price > max_price:
            raise ValidationError("Minimum price cannot exceed maximum price")

        products = self.repo.search_products(
            query=query,
            category_id=category_id,
            category_name=category_name,
            brand=brand,
            min_price=min_price,
            max_price=max_price,
            in_stock_only=in_stock_only,
            include_inactive=include_inactive,
            limit=limit,
        )

        if min_ram_gb is not None:
            filtered: list[Product] = []
            for p in products:
                ram_gb = _extract_ram_gb(p.specifications or {})
                if ram_gb is not None and ram_gb >= min_ram_gb:
                    filtered.append(p)
            products = filtered

        return [_to_product_response(p) for p in products]

    def get_product(self, product_id: int, include_inactive: bool = False) -> ProductResponse:
        product = self.repo.get_product(product_id, include_inactive=include_inactive)
        if product is None:
            raise NotFoundError(f"Product with id {product_id} was not found")
        return _to_product_response(product)

    def create_product(self, data: ProductCreateRequest) -> ProductResponse:
        category = self.repo.get_category(data.category_id)
        if category is None:
            raise NotFoundError(f"Category with id {data.category_id} was not found")

        product = Product(
            name=data.name.strip(),
            description=data.description,
            brand=data.brand.strip(),
            category_id=data.category_id,
            price=data.price,
            specifications=data.specifications,
            is_active=data.is_active,
        )
        self.db.add(product)
        self.db.flush()
        self.db.add(Inventory(product_id=product.id, available_quantity=data.initial_stock))
        self.db.commit()
        return self.get_product(product.id, include_inactive=True)

    def update_product(self, product_id: int, data: ProductUpdateRequest) -> ProductResponse:
        product = self.repo.get_product(product_id, include_inactive=True)
        if product is None:
            raise NotFoundError(f"Product with id {product_id} was not found")

        if data.category_id is not None and self.repo.get_category(data.category_id) is None:
            raise NotFoundError(f"Category with id {data.category_id} was not found")

        update_fields = data.model_dump(exclude_unset=True)
        for field, value in update_fields.items():
            if isinstance(value, str) and field in {"name", "brand"}:
                value = value.strip()
            setattr(product, field, value)

        self.db.commit()
        return self.get_product(product.id, include_inactive=True)

    def deactivate_product(self, product_id: int) -> ProductResponse:
        product = self.repo.get_product(product_id, include_inactive=True)
        if product is None:
            raise NotFoundError(f"Product with id {product_id} was not found")
        product.is_active = False
        self.db.commit()
        return self.get_product(product.id, include_inactive=True)

    def get_inventory(self, product_id: int) -> InventoryResponse:
        product = self.repo.get_product(product_id, include_inactive=True)
        if product is None or product.inventory is None:
            raise NotFoundError(f"Inventory for product {product_id} was not found")
        return InventoryResponse(
            product_id=product.id,
            product_name=product.name,
            available_quantity=product.inventory.available_quantity,
            updated_at=product.inventory.updated_at,
        )

    def update_inventory(self, product_id: int, data: InventoryUpdateRequest) -> InventoryResponse:
        product = self.repo.get_product(product_id, include_inactive=True)
        if product is None:
            raise NotFoundError(f"Product with id {product_id} was not found")

        if product.inventory is None:
            inv = Inventory(product_id=product.id, available_quantity=data.available_quantity)
            self.db.add(inv)
        else:
            product.inventory.available_quantity = data.available_quantity

        self.db.commit()
        return self.get_inventory(product.id)

    def compare_products(self, product_ids: list[int]) -> dict[str, Any]:
        """Build a grounded specification comparison matrix from actual database records."""
        unique_ids = list(dict.fromkeys(product_ids))
        if len(unique_ids) < 2:
            raise ValidationError("At least two distinct products are required for comparison")

        products = self.repo.get_products_by_ids(unique_ids)
        if len(products) < 2:
            raise NotFoundError("Could not find at least two active products to compare")

        product_map = {p.id: p for p in products}
        ordered = [product_map[pid] for pid in unique_ids if pid in product_map]

        all_spec_keys: list[str] = []
        for p in ordered:
            for key in (p.specifications or {}).keys():
                if key not in all_spec_keys:
                    all_spec_keys.append(key)

        rows: list[dict[str, Any]] = [
            {
                "attribute": "Brand",
                "values": {str(p.id): p.brand for p in ordered},
            },
            {
                "attribute": "Category",
                "values": {str(p.id): p.category.category_name if p.category else "N/A" for p in ordered},
            },
            {
                "attribute": "Price (Rs.)",
                "values": {str(p.id): f"{p.price:,.2f}" for p in ordered},
            },
            {
                "attribute": "Available Stock",
                "values": {
                    str(p.id): f"{p.inventory.available_quantity} in stock"
                    if p.inventory and p.inventory.available_quantity > 0
                    else "Out of stock"
                    for p in ordered
                },
            },
        ]

        for key in all_spec_keys:
            label = key.replace("_", " ").title()
            rows.append(
                {
                    "attribute": label,
                    "values": {
                        str(p.id): str(p.specifications[key])
                        if p.specifications and key in p.specifications and p.specifications[key] not in (None, "")
                        else "Not specified"
                        for p in ordered
                    },
                }
            )

        return {
            "products": [_to_product_response(p).model_dump(mode="json") for p in ordered],
            "rows": rows,
        }
