"""Conversation history and contextual state manager."""

from typing import Any, Optional

from app.database.session import MongoSession

from app.core.exceptions import NotFoundError
from app.database.base import utcnow
from app.models.assistant import (
    Conversation,
    ConversationMessage,
    PendingAction,
    PendingActionStatus,
)


class ConversationManager:
    """Persists conversation turns, product context, and pending confirmations."""

    def __init__(self, db: MongoSession):
        self.db = db

    def get_or_create_conversation(self, user_id: int, conversation_id: Optional[str]) -> Conversation:
        if conversation_id:
            conv = self.db.get(Conversation, conversation_id)
            if conv is None or conv.user_id != user_id:
                raise NotFoundError("Conversation was not found")
            return conv

        conv = Conversation(user_id=user_id, title="Shopping Assistant")
        self.db.add(conv)
        self.db.commit()
        self.db.refresh(conv)
        return conv

    def list_user_conversations(self, user_id: int) -> list[Conversation]:
        return self.db.find(Conversation, {"user_id": user_id}, sort=[("updated_at", -1)])

    def get_conversation_with_messages(self, user_id: int, conversation_id: str) -> Conversation:
        conv = self.db.get(Conversation, conversation_id)
        if conv is None or conv.user_id != user_id:
            raise NotFoundError("Conversation was not found")
        conv.messages = self.db.find(
            ConversationMessage,
            {"conversation_id": conversation_id},
            sort=[("created_at", 1)],
        )
        return conv

    def add_message(
        self,
        *,
        conversation_id: str,
        role: str,
        content: str,
        intent: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> ConversationMessage:
        msg = ConversationMessage(
            conversation_id=conversation_id,
            role=role,
            content=content,
            intent=intent,
            metadata_json=metadata or {},
        )
        self.db.add(msg)
        conv = self.db.get(Conversation, conversation_id)
        if conv is not None:
            conv.updated_at = utcnow()
        self.db.commit()
        self.db.refresh(msg)
        return msg

    def get_recent_llm_history(self, conversation_id: str, limit: int = 8) -> list[dict[str, str]]:
        rows = self.db.find(
            ConversationMessage,
            {"conversation_id": conversation_id},
            sort=[("created_at", -1)],
            limit=limit,
        )
        rows.reverse()
        return [{"role": r.role, "content": r.content} for r in rows]

    def get_last_product_ids(self, conversation_id: str) -> list[int]:
        for msg in self.db.find(
            ConversationMessage,
            {"conversation_id": conversation_id, "role": "assistant"},
            sort=[("created_at", -1)],
            limit=5,
        ):
            pids = (msg.metadata_json or {}).get("product_ids")
            if isinstance(pids, list) and pids:
                return [int(pid) for pid in pids]
        return []

    def get_active_pending_action(self, user_id: int, conversation_id: str) -> Optional[PendingAction]:
        now = utcnow()
        pending_actions = self.db.find(
            PendingAction,
            {
                "user_id": user_id,
                "conversation_id": conversation_id,
                "status": PendingActionStatus.PENDING.value,
            },
            sort=[("created_at", -1)],
            limit=1,
        )
        pending = pending_actions[0] if pending_actions else None
        if pending is None:
            return None
        expires_at = pending.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=now.tzinfo)
        if expires_at < now:
            pending.status = PendingActionStatus.EXPIRED.value
            self.db.commit()
            return None
        return pending
