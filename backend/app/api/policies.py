"""Public store policy endpoints."""

from fastapi import APIRouter

from app.services.policy_service import PolicyService

router = APIRouter(prefix="/api/policies", tags=["Store Policies"])


@router.get("/returns", response_model=dict[str, str])
def get_return_policy() -> dict[str, str]:
    return PolicyService().get_return_policy()
