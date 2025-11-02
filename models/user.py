from datetime import datetime
from typing import Optional, Dict, Any


class User:
    """Model đại diện cho user trong hệ thống"""
    
    def __init__(
        self,
        user_id: str,
        username: str,
        email: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.user_id = user_id
        self.username = username
        self.email = email
        self.metadata = metadata or {}
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Chuyển đổi user thành dictionary để lưu vào MongoDB"""
        return {
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "metadata": self.metadata,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
    
    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "User":
        """Tạo User object từ dictionary"""
        return User(
            user_id=data.get("user_id"),
            username=data.get("username"),
            email=data.get("email"),
            metadata=data.get("metadata", {}),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at")
        )
