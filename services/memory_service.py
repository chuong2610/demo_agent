from typing import List, Optional
import logging

from services.mongodb_service import MongoDBService
from models import ChatMessage, MessageRole

logger = logging.getLogger(__name__)


class MemoryService:
    """Service quản lý memory của hệ thống bao gồm knowledge base và chat history"""
    
    def __init__(self, mongodb_service: MongoDBService):
        """
        Khởi tạo Memory Service
        
        Args:
            mongodb_service: MongoDB service instance
        """
        self.db = mongodb_service
    
    # ==================== CHAT CONTEXT ====================
    
    def get_conversation_context(self, user_id: str, message_limit: int = 10) -> str:
        """
        Lấy context từ lịch sử chat để gửi cho AI
        
        Args:
            user_id: ID của user
            message_limit: Số lượng tin nhắn gần nhất (mặc định 10)
        
        Returns:
            String chứa lịch sử chat formatted
        """
        try:
            messages = self.db.get_recent_messages(user_id, limit=message_limit)
            
            if not messages:
                return ""
            
            # Format messages thành string
            context_parts = []
            for msg in messages:
                role = "User" if msg.role == MessageRole.USER else "Assistant"
                context_parts.append(f"{role}: {msg.content}")
            
            return "\n".join(context_parts)
        except Exception as e:
            logger.error(f"Error getting conversation context: {e}")
            return ""
    
    def get_formatted_messages(self, user_id: str, message_limit: int = 10) -> List[dict]:
        """
        Lấy messages formatted cho Semantic Kernel
        
        Args:
            user_id: ID của user
            message_limit: Số lượng tin nhắn gần nhất
        
        Returns:
            List of message dictionaries
        """
        try:
            messages = self.db.get_recent_messages(user_id, limit=message_limit)
            
            formatted = []
            for msg in messages:
                formatted.append({
                    "role": msg.role.value,
                    "content": msg.content
                })
            
            return formatted
        except Exception as e:
            logger.error(f"Error getting formatted messages: {e}")
            return []
    
    # ==================== KNOWLEDGE BASE ====================
    
    def get_user_context(self, user_id: str) -> str:
        """
        Lấy context từ kiến thức lịch sử của user
        
        Args:
            user_id: ID của user
        
        Returns:
            String chứa kiến thức về user
        """
        try:
            knowledge_items = self.db.get_user_knowledge(user_id, limit=10)
            
            if not knowledge_items:
                return ""
            
            context = "User's previous information:\n" + "\n".join(f"- {item}" for item in knowledge_items)
            return context
        except Exception as e:
            logger.error(f"Error getting user context: {e}")
            return ""
    
    def get_system_context(self, category: Optional[str] = None) -> str:
        """
        Lấy context từ knowledge base hệ thống
        
        Args:
            category: Category của knowledge (optional)
        
        Returns:
            String chứa kiến thức hệ thống
        """
        try:
            knowledge_items = self.db.get_system_knowledge(category=category, limit=20)
            
            if not knowledge_items:
                return ""
            
            context = "System Knowledge Base:\n" + "\n".join(f"- {item}" for item in knowledge_items)
            return context
        except Exception as e:
            logger.error(f"Error getting system context: {e}")
            return ""
    
    def build_full_context(
        self,
        user_id: str,
        message_limit: int = 10,
        include_user_knowledge: bool = True,
        include_system_knowledge: bool = True,
        system_knowledge_category: Optional[str] = None
    ) -> str:
        """
        Xây dựng full context bao gồm chat history, user knowledge và system knowledge
        
        Args:
            user_id: ID của user
            message_limit: Số lượng tin nhắn gần nhất
            include_user_knowledge: Có include kiến thức user không
            include_system_knowledge: Có include kiến thức hệ thống không
            system_knowledge_category: Category của system knowledge
        
        Returns:
            Full context string
        """
        context_parts = []
        
        # System knowledge
        if include_system_knowledge:
            system_context = self.get_system_context(system_knowledge_category)
            if system_context:
                context_parts.append(system_context)
        
        # User knowledge
        if include_user_knowledge:
            user_context = self.get_user_context(user_id)
            if user_context:
                context_parts.append(user_context)
        
        # Chat history
        chat_context = self.get_conversation_context(user_id, message_limit)
        if chat_context:
            context_parts.append(f"Recent Conversation:\n{chat_context}")
        
        return "\n\n".join(context_parts)
    
    # ==================== SAVE OPERATIONS ====================
    
    def save_user_message(self, user_id: str, content: str) -> bool:
        """Lưu tin nhắn của user"""
        message = ChatMessage(role=MessageRole.USER, content=content)
        return self.db.add_message_to_history(user_id, message)
    
    def save_assistant_message(self, user_id: str, content: str) -> bool:
        """Lưu tin nhắn của assistant"""
        message = ChatMessage(role=MessageRole.ASSISTANT, content=content)
        return self.db.add_message_to_history(user_id, message)
    
    def save_user_knowledge(self, user_id: str, knowledge: str) -> bool:
        """Lưu kiến thức về user"""
        return self.db.save_user_knowledge(user_id, knowledge)
    
    def save_system_knowledge(self, knowledge: str, category: str) -> bool:
        """Lưu kiến thức hệ thống"""
        return self.db.save_system_knowledge(knowledge, category)
