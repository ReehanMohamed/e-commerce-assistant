from decimal import Decimal

import pytest
from pymongo.errors import DuplicateKeyError

from app.database.session import MongoSession
from app.models.product import Category, Product


def test_mongodb_document_round_trip_and_unique_indexes(db_session: MongoSession) -> None:
    category = db_session.find_one(Category, {"category_name": "Laptops"})
    assert category is not None
    product = Product(
        name="Precision Decimal Test",
        brand="CommerceAssist",
        category_id=category.id,
        price=Decimal("1234.56"),
    )
    db_session.add(product)

    reloaded = MongoSession(db_session.database).get(Product, product.id)
    assert reloaded is not None
    assert reloaded.price == Decimal("1234.56")

    with pytest.raises(DuplicateKeyError):
        db_session.database.users.insert_one(
            {"id": 999, "email": "admin@commerceassist.com"}
        )
