"""AI Assistant API endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from app.database.session import MongoSession

from app.agents.cart import CartAgent
from app.core.llm_client import GroqClient
from app.database.session import get_db
from app.models.user import User
from app.orchestrator.conversation_manager import ConversationManager
from app.orchestrator.router import OrchestratorRouter
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    ConfirmActionRequest,
    ConfirmActionResponse,
    ConversationHistoryResponse,
    ConversationMessageResponse,
)
from app.security.dependencies import get_current_user

router = APIRouter(prefix="/api/assistant", tags=["AI Assistant"])


@router.post("/chat", response_model=AssistantChatResponse)
def chat_with_assistant(
    payload: AssistantChatRequest,
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> AssistantChatResponse:
    return OrchestratorRouter(db).handle_message(
        user_id=current_user.id,
        message=payload.message,
        conversation_id=payload.conversation_id,
    )


@router.post("/confirm-action", response_model=ConfirmActionResponse)
def confirm_pending_action(
    payload: ConfirmActionRequest,
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> ConfirmActionResponse:
    result = CartAgent(db, GroqClient()).execute_pending_action(
        user_id=current_user.id,
        confirmation_token=payload.confirmation_token,
        approved=payload.approved,
    )
    return ConfirmActionResponse(**result)


@router.get("/history", response_model=list[ConversationHistoryResponse])
def get_assistant_history(
    conversation_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> list[ConversationHistoryResponse]:
    manager = ConversationManager(db)
    if conversation_id:
        convs = [manager.get_conversation_with_messages(current_user.id, conversation_id)]
    else:
        convs = manager.list_user_conversations(current_user.id)

    return [
        ConversationHistoryResponse(
            conversation_id=c.id,
            title=c.title,
            messages=[
                ConversationMessageResponse(
                    id=m.id,
                    role=m.role,
                    content=m.content,
                    intent=m.intent,
                    metadata=m.metadata_json or {},
                    created_at=m.created_at,
                )
                for m in c.messages
            ],
        )
        for c in convs
    ]
