"""Authentication and user account business logic."""

from app.database.session import MongoSession

from app.core.exceptions import ConflictError, UnauthorizedError
from app.models.cart import Cart
from app.models.user import User, UserRole
from app.schemas.auth import AuthTokenResponse, UserLoginRequest, UserRegisterRequest, UserResponse
from app.security.auth import create_access_token, hash_password, verify_password


class AuthService:
    """Handles user registration, login, and user queries."""

    def __init__(self, db: MongoSession):
        self.db = db

    def register(self, data: UserRegisterRequest) -> AuthTokenResponse:
        normalized_email = data.email.strip().lower()
        existing = self.db.find_one(User, {"email": normalized_email})
        if existing is not None:
            raise ConflictError("An account with this email already exists")

        user = User(
            name=data.name.strip(),
            email=normalized_email,
            password_hash=hash_password(data.password),
            role=UserRole.CUSTOMER.value,
        )
        self.db.add(user)
        # Provision an isolated cart for the new customer.
        self.db.add(Cart(user_id=user.id))
        self.db.commit()
        self.db.refresh(user)

        token = create_access_token(subject=user.id, role=user.role)
        return AuthTokenResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )

    def login(self, data: UserLoginRequest) -> AuthTokenResponse:
        normalized_email = data.email.strip().lower()
        user = self.db.find_one(User, {"email": normalized_email})
        if user is None or not verify_password(data.password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")

        token = create_access_token(subject=user.id, role=user.role)
        return AuthTokenResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )

    def list_users(self) -> list[UserResponse]:
        users = self.db.find(User, sort=[("id", 1)])
        return [UserResponse.model_validate(u) for u in users]
