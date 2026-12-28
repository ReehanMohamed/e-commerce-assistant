"""Synchronous MongoDB client, document session and collection indexes."""

from dataclasses import fields, is_dataclass
from datetime import date, datetime, time, timezone
from decimal import Decimal
from typing import Any, Generator, TypeVar

from bson.decimal128 import Decimal128
from pymongo import ASCENDING, DESCENDING, MongoClient, ReturnDocument
from pymongo.database import Database

from app.core.config import get_settings
from app.database.base import utcnow

T = TypeVar("T")

COLLECTIONS: dict[str, str] = {
    "User": "users",
    "Category": "categories",
    "Product": "products",
    "Inventory": "inventory",
    "Cart": "carts",
    "CartItem": "cart_items",
    "Order": "orders",
    "OrderItem": "order_items",
    "Conversation": "conversations",
    "ConversationMessage": "conversation_messages",
    "PendingAction": "pending_actions",
}


def _encode(value: Any) -> Any:
    if isinstance(value, Decimal):
        return Decimal128(value)
    if isinstance(value, date) and not isinstance(value, datetime):
        return datetime.combine(value, time.min, tzinfo=timezone.utc)
    if isinstance(value, dict):
        return {key: _encode(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_encode(item) for item in value]
    return value


def _decode(value: Any) -> Any:
    if isinstance(value, Decimal128):
        return value.to_decimal()
    if isinstance(value, datetime) and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    if isinstance(value, dict):
        return {key: _decode(item) for key, item in value.items() if key != "_id"}
    if isinstance(value, list):
        return [_decode(item) for item in value]
    return value


class MongoSession:
    """Small identity-tracking document unit-of-work used by synchronous services."""

    def __init__(self, database: Database):
        self.database = database
        self._tracked: dict[tuple[str, Any], Any] = {}

    def _collection(self, model: type) -> Any:
        return self.database[COLLECTIONS[model.__name__]]

    @staticmethod
    def _document(instance: Any) -> dict[str, Any]:
        if not is_dataclass(instance):
            raise TypeError("MongoDB documents must be dataclass instances")
        return {
            field.name: _encode(getattr(instance, field.name))
            for field in fields(instance)
            if field.name not in {"id"} and not field.name.startswith("_")
            and field.name not in {"category", "inventory", "product", "cart", "user", "items", "orders",
                                   "conversations", "pending_actions", "messages"}
        }

    def _from_document(self, model: type[T], document: dict[str, Any] | None) -> T | None:
        if document is None:
            return None
        values = _decode(document)
        values.pop("image_url", None)
        values["id"] = document["id"]
        if model.__name__ == "Order" and isinstance(values.get("estimated_delivery"), datetime):
            values["estimated_delivery"] = values["estimated_delivery"].date()
        instance = model(**values)
        self._tracked[(model.__name__, instance.id)] = instance
        return instance

    def get(self, model: type[T], identifier: Any) -> T | None:
        return self._from_document(model, self._collection(model).find_one({"id": identifier}))

    def find(
        self,
        model: type[T],
        query: dict[str, Any] | None = None,
        *,
        sort: list[tuple[str, int]] | None = None,
        limit: int | None = None,
    ) -> list[T]:
        cursor = self._collection(model).find(query or {})
        if sort:
            cursor = cursor.sort(sort)
        if limit is not None:
            cursor = cursor.limit(limit)
        return [self._from_document(model, doc) for doc in cursor]

    def find_one(self, model: type[T], query: dict[str, Any]) -> T | None:
        return self._from_document(model, self._collection(model).find_one(query))

    def count(self, model: type[T]) -> int:
        return self._collection(model).count_documents({})

    def sum(self, model: type, field_name: str) -> Decimal:
        rows = self._collection(model).find({}, {field_name: 1})
        return sum((_decode(row).get(field_name, Decimal("0")) for row in rows), Decimal("0"))

    def decrement_inventory(self, product_id: int, quantity: int) -> bool:
        result = self.database.inventory.update_one(
            {"product_id": product_id, "available_quantity": {"$gte": quantity}},
            {"$inc": {"available_quantity": -quantity}},
        )
        return result.modified_count == 1

    def increment_inventory(self, product_id: int, quantity: int) -> None:
        self.database.inventory.update_one(
            {"product_id": product_id},
            {"$inc": {"available_quantity": quantity}},
        )

    def add(self, instance: Any) -> None:
        model_name = type(instance).__name__
        collection = self.database[COLLECTIONS[model_name]]
        if getattr(instance, "id", None) is None:
            sequence = self.database.counters.find_one_and_update(
                {"_id": model_name},
                {"$inc": {"value": 1}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
            instance.id = sequence["value"]
        self._tracked[(model_name, instance.id)] = instance
        collection.replace_one(
            {"id": instance.id},
            {"id": instance.id, **self._document(instance)},
            upsert=True,
        )

    def add_all(self, instances: list[Any]) -> None:
        for instance in instances:
            self.add(instance)

    def delete(self, instance: Any) -> None:
        model_name = type(instance).__name__
        self.database[COLLECTIONS[model_name]].delete_one({"id": instance.id})
        self._tracked.pop((model_name, instance.id), None)

    def commit(self) -> None:
        for (model_name, identifier), instance in list(self._tracked.items()):
            collection = self.database[COLLECTIONS[model_name]]
            existing = collection.find_one({"id": identifier})
            document = {"id": identifier, **self._document(instance)}
            if existing is not None and hasattr(instance, "updated_at"):
                old_values = _decode(existing)
                new_values = _decode(document)
                if any(old_values.get(key) != value for key, value in new_values.items() if key != "updated_at"):
                    instance.updated_at = utcnow()
                    document["updated_at"] = instance.updated_at
            collection.replace_one(
                {"id": identifier},
                document,
                upsert=True,
            )

    def flush(self) -> None:
        self.commit()

    def refresh(self, instance: Any) -> None:
        fresh = self.database[COLLECTIONS[type(instance).__name__]].find_one({"id": instance.id})
        if fresh is None:
            return
        for key, value in _decode(fresh).items():
            if hasattr(instance, key):
                setattr(instance, key, value)

    def rollback(self) -> None:
        self._tracked.clear()

    def close(self) -> None:
        self._tracked.clear()


settings = get_settings()
client = MongoClient(
    settings.DATABASE_URL,
    serverSelectionTimeoutMS=5000,
    connectTimeoutMS=5000,
)
database = client[settings.MONGODB_DATABASE]


def create_indexes(db: Database = database) -> None:
    """Create uniqueness and lookup indexes required by application queries."""
    db.products.update_many({"image_url": {"$exists": True}}, {"$unset": {"image_url": ""}})
    db.users.create_index("email", unique=True)
    db.categories.create_index("category_name", unique=True)
    db.products.create_index([("brand", ASCENDING), ("is_active", ASCENDING)])
    db.products.create_index([("category_id", ASCENDING), ("is_active", ASCENDING)])
    db.products.create_index([("name", ASCENDING), ("is_active", ASCENDING)])
    db.inventory.create_index("product_id", unique=True)
    db.carts.create_index("user_id", unique=True)
    db.cart_items.create_index([("cart_id", ASCENDING), ("product_id", ASCENDING)], unique=True)
    db.orders.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.orders.create_index("status")
    db.order_items.create_index("order_id")
    db.conversations.create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)])
    db.conversation_messages.create_index([("conversation_id", ASCENDING), ("created_at", DESCENDING)])
    db.pending_actions.create_index([("user_id", ASCENDING), ("conversation_id", ASCENDING), ("status", ASCENDING)])


def get_db() -> Generator[MongoSession, None, None]:
    """Yield a request-scoped document session."""
    session = MongoSession(database)
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def close_database() -> None:
    client.close()
