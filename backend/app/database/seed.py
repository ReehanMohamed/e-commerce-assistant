"""Idempotent database seed script for initial account and category data."""

from app.database.session import MongoSession

from app.models import (
    Cart,
    Category,
    User,
    UserRole,
)
from app.security.auth import hash_password


def seed_database(db: MongoSession) -> None:
    """Create the initial accounts and ensure default product categories exist."""
    existing_admin = db.find_one(User, {"email": "admin@commerceassist.com"})
    if existing_admin is None:
        admin = User(
            name="Store Administrator",
            email="admin@commerceassist.com",
            password_hash=hash_password("Admin123!"),
            role=UserRole.ADMIN.value,
        )
        customer = User(
            name="Aarav Sharma",
            email="customer@commerceassist.com",
            password_hash=hash_password("Customer123!"),
            role=UserRole.CUSTOMER.value,
        )
        db.add_all([admin, customer])
        db.flush()
        db.add(Cart(user_id=customer.id))

    categories_data = [
        ("Laptops", "High-performance laptops for work, study, and gaming"),
        ("Smartphones", "Latest 5G Android and iOS smartphones"),
        ("Audio & Headphones", "Wireless headphones, earbuds, and speakers"),
        ("Accessories", "Mice, keyboards, hubs, and everyday tech gear"),
        ("Tablets", "Tablets and e-readers for work and entertainment"),
        ("Cameras", "Digital cameras, lenses, and photography equipment"),
        ("Gaming Consoles", "Gaming consoles and related equipment"),
        ("Smart Home", "Connected devices and home automation products"),
    ]
    for name, desc in categories_data:
        if db.find_one(Category, {"category_name": name}) is None:
            db.add(Category(category_name=name, description=desc))
    db.commit()
