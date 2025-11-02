from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum


class MessageRole(str, Enum):
    """Các role của message trong chat"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatMessage:
    """Model đại diện cho một tin nhắn trong chat"""
    
    def __init__(
        self,
        role: MessageRole,
        content: str,
        timestamp: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.role = role
        self.content = content
        self.timestamp = timestamp or datetime.utcnow()
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Chuyển đổi message thành dictionary"""
        return {
            "role": self.role.value,
            "content": self.content,
            "timestamp": self.timestamp,
            "metadata": self.metadata
        }
    
    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "ChatMessage":
        """Tạo ChatMessage từ dictionary"""
        return ChatMessage(
            role=MessageRole(data.get("role")),
            content=data.get("content"),
            timestamp=data.get("timestamp"),
            metadata=data.get("metadata", {})
        )


class ChatHistory:
    """Model quản lý lịch sử chat của một user"""
    
    def __init__(
        self,
        user_id: str,
        messages: Optional[List[ChatMessage]] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.user_id = user_id
        self.messages = messages or []
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def add_message(self, message: ChatMessage):
        """Thêm message vào lịch sử"""
        self.messages.append(message)
        self.updated_at = datetime.utcnow()
    
    def get_recent_messages(self, limit: int = 10) -> List[ChatMessage]:
        """Lấy N tin nhắn gần nhất"""
        return self.messages[-limit:] if len(self.messages) > limit else self.messages
    
    def to_dict(self) -> Dict[str, Any]:
        """Chuyển đổi chat history thành dictionary"""
        return {
            "user_id": self.user_id,
            "messages": [msg.to_dict() for msg in self.messages],
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
    
    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "ChatHistory":
        """Tạo ChatHistory từ dictionary"""
        messages = [ChatMessage.from_dict(msg) for msg in data.get("messages", [])]
        return ChatHistory(
            user_id=data.get("user_id"),
            messages=messages,
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at")
        )
