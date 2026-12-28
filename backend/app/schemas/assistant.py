"""AI Assistant & Orchestrator schemas."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[str] = None


class PendingActionPreview(BaseModel):
    confirmation_token: str
    action_type: str
    summary: str
    details: dict[str, Any]
    expires_at: datetime


class AssistantChatResponse(BaseModel):
    conversation_id: str
    intent: str
    agent_used: str
    reply: str
    products: list[dict[str, Any]] = Field(default_factory=list)
    comparison: Optional[dict[str, Any]] = None
    pending_action: Optional[PendingActionPreview] = None
    cart: Optional[dict[str, Any]] = None
    orders: list[dict[str, Any]] = Field(default_factory=list)
    suggested_questions: list[str] = Field(default_factory=list)


class ConfirmActionRequest(BaseModel):
    confirmation_token: str
    approved: bool = True


class ConfirmActionResponse(BaseModel):
    status: str
    message: str
    cart: Optional[dict[str, Any]] = None


class ConversationMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    intent: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ConversationHistoryResponse(BaseModel):
    conversation_id: str
    title: str
    messages: list[ConversationMessageResponse]
