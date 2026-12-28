"""MongoDB repository for categories, products, and inventory."""

import re
from decimal import Decimal
from typing import Optional

from app.database.session import MongoSession
from app.models.inventory import Inventory
from app.models.product import Category, Product


class ProductRepository:
    def __init__(self, db: MongoSession):
        self.db = db

    def _hydrate(self, product: Product) -> Product:
        product.category = self.db.get(Category, product.category_id)
        product.inventory = self.db.find_one(Inventory, {"product_id": product.id})
        return product

    def list_categories(self) -> list[Category]:
        return self.db.find(Category, sort=[("category_name", 1)])

    def get_category(self, category_id: int) -> Optional[Category]:
        return self.db.get(Category, category_id)

    def get_category_by_name(self, name: str) -> Optional[Category]:
        return self.db.find_one(Category, {"category_name": re.compile(f"^{re.escape(name.strip())}$", re.IGNORECASE)})

    def create_category(self, category_name: str, description: Optional[str]) -> Category:
        category = Category(category_name=category_name.strip(), description=description)
        self.db.add(category)
        return category

    def get_product(self, product_id: int, include_inactive: bool = False) -> Optional[Product]:
        product = self.db.get(Product, product_id)
        if product is None or (not include_inactive and not product.is_active):
            return None
        return self._hydrate(product)

    def search_products(
        self,
        *,
        query: Optional[str] = None,
        category_id: Optional[int] = None,
        category_name: Optional[str] = None,
        brand: Optional[str] = None,
        min_price: Optional[Decimal] = None,
        max_price: Optional[Decimal] = None,
        in_stock_only: bool = False,
        include_inactive: bool = False,
        limit: int = 50,
    ) -> list[Product]:
        products = self.db.find(
            Product,
            {} if include_inactive else {"is_active": True},
            sort=[("id", 1)],
        )
        matched: list[Product] = []
        query_re = re.compile(re.escape(query.strip()), re.IGNORECASE) if query and query.strip() else None
        brand_re = re.compile(re.escape(brand.strip()), re.IGNORECASE) if brand and brand.strip() else None
        category_re = (
            re.compile(re.escape(category_name.strip()), re.IGNORECASE)
            if category_name and category_name.strip()
            else None
        )
        for product in products:
            category = self.db.get(Category, product.category_id)
            if category_id is not None and product.category_id != category_id:
                continue
            if category_re and (category is None or not category_re.search(category.category_name)):
                continue
            if brand_re and not brand_re.search(product.brand):
                continue
            if min_price is not None and product.price < min_price:
                continue
            if max_price is not None and product.price > max_price:
                continue
            if query_re and not any(
                query_re.search(value or "")
                for value in (product.name, product.description, product.brand, category.category_name if category else "")
            ):
                continue
            product.category = category
            product.inventory = self.db.find_one(Inventory, {"product_id": product.id})
            if in_stock_only and (product.inventory is None or product.inventory.available_quantity <= 0):
                continue
            matched.append(product)
            if len(matched) >= limit:
                break
        return matched

    def get_products_by_ids(self, product_ids: list[int]) -> list[Product]:
        if not product_ids:
            return []
        return [
            self._hydrate(product)
            for product in self.db.find(
                Product,
                {"id": {"$in": product_ids}, "is_active": True},
                sort=[("id", 1)],
            )
        ]
