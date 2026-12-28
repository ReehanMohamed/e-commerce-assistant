import mongomock
from decimal import Decimal

from app.database.seed import seed_database
from app.database.session import MongoSession, create_indexes
from app.models import Category, Product, User


def test_seed_bootstraps_accounts_without_products_and_preserves_existing_data() -> None:
    client = mongomock.MongoClient()
    database = client["seed_test"]
    create_indexes(database)
    db = MongoSession(database)

    seed_database(db)

    assert db.count(User) == 2
    assert db.count(Category) == 8
    assert db.count(Product) == 0

    category = db.find_one(Category, {"category_name": "Laptops"})
    assert category is not None
    existing_product = Product(
        name="Existing product",
        brand="Existing brand",
        category_id=category.id,
        price=Decimal("12.34"),
    )
    db.add(existing_product)
    db.commit()
    seed_database(db)

    assert db.count(Product) == 1
    assert db.get(Product, existing_product.id).name == "Existing product"
    assert db.count(User) == 2
    assert db.count(Category) == 8

    db.close()
    client.close()


def test_seed_adds_missing_categories_when_admin_already_exists() -> None:
    client = mongomock.MongoClient()
    database = client["seed_existing_admin_test"]
    create_indexes(database)
    db = MongoSession(database)

    seed_database(db)
    seeded_admin = db.find_one(User, {"email": "admin@commerceassist.com"})
    assert seeded_admin is not None
    seeded_admin.role = "admin"
    db.add(seeded_admin)
    db.commit()
    for category in db.find(Category):
        db.delete(category)

    seed_database(db)

    categories = db.find(Category)
    assert len(categories) == 8
    assert db.find_one(User, {"email": "admin@commerceassist.com"}).role == "admin"

    db.close()
    client.close()
