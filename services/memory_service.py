from typing import List, Optional
import logging

from services.mongodb_service import MongoDBService
from services.semantic_memory_service import SemanticMemoryService
from models import ChatMessage, MessageRole

logger = logging.getLogger(__name__)


class MemoryService:
    """
    Service quản lý memory của hệ thống
    - Chat history: Lưu trong MongoDB
    - Knowledge base: Lưu trong Semantic Memory (Azure AI Search + Google Embeddings)
    """
    
    def __init__(
        self,
        mongodb_service: MongoDBService,
        semantic_memory_service: SemanticMemoryService
    ):
        """
        Khởi tạo Memory Service
        
        Args:
            mongodb_service: MongoDB service instance (cho chat history)
            semantic_memory_service: Semantic Memory service instance (cho knowledge base)
        """
        self.db = mongodb_service
        self.semantic_memory = semantic_memory_service
    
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
    
    # ==================== KNOWLEDGE BASE (SEMANTIC MEMORY) ====================
    
    async def get_user_context(self, user_id: str, current_message: str = "") -> str:
        """
        Lấy context từ kiến thức lịch sử của user (từ Semantic Memory)
        
        Args:
            user_id: ID của user
            current_message: Tin nhắn hiện tại để tìm kiếm semantic
        
        Returns:
            String chứa kiến thức về user
        """
        try:
            if current_message:
                # Tìm kiếm semantic dựa trên message
                return await self.semantic_memory.build_user_context(
                    user_id=user_id,
                    current_message=current_message,
                    limit=5
                )
            else:
                # Lấy tất cả knowledge
                knowledge_items = await self.semantic_memory.get_all_user_knowledge(
                    user_id=user_id,
                    limit=5
                )
                
                if not knowledge_items:
                    return ""
                
                context = "User's previous information:\n" + "\n".join(f"- {item}" for item in knowledge_items)
                return context
        except Exception as e:
            logger.error(f"Error getting user context: {e}")
            return ""
    
    async def get_system_context(
        self,
        current_message: str = "",
        category: Optional[str] = None
    ) -> str:
        """
        Lấy context từ knowledge base hệ thống (từ Semantic Memory)
        
        Args:
            current_message: Tin nhắn hiện tại để tìm kiếm semantic
            category: Category của knowledge (optional)
        
        Returns:
            String chứa kiến thức hệ thống
        """
        try:
            if current_message:
                # Tìm kiếm semantic dựa trên message
                return await self.semantic_memory.build_system_context(
                    current_message=current_message,
                    category=category,
                    limit=5
                )
            else:
                # Lấy tất cả system knowledge
                knowledge_items = await self.semantic_memory.get_all_system_knowledge(limit=10)
                
                if not knowledge_items:
                    return ""
                
                context = "System Knowledge Base:\n" + "\n".join(f"- {item}" for item in knowledge_items)
                return context
        except Exception as e:
            logger.error(f"Error getting system context: {e}")
            return ""
    
    async def build_full_context(
        self,
        user_id: str,
        current_message: str,
        message_limit: int = 10,
        include_user_knowledge: bool = True,
        include_system_knowledge: bool = True,
        system_knowledge_category: Optional[str] = None
    ) -> str:
        """
        Xây dựng full context bao gồm chat history và semantic knowledge
        
        Args:
            user_id: ID của user
            current_message: Tin nhắn hiện tại
            message_limit: Số lượng tin nhắn gần nhất
            include_user_knowledge: Có include kiến thức user không
            include_system_knowledge: Có include kiến thức hệ thống không
            system_knowledge_category: Category của system knowledge
        
        Returns:
            Full context string
        """
        context_parts = []
        
        # Semantic knowledge (based on current message)
        if include_system_knowledge or include_user_knowledge:
            semantic_context = await self.semantic_memory.build_full_context(
                user_id=user_id,
                current_message=current_message,
                include_system=include_system_knowledge,
                include_user=include_user_knowledge,
                system_category=system_knowledge_category,
                limit=5
            )
            if semantic_context:
                context_parts.append(semantic_context)
        
        # Chat history
        chat_context = self.get_conversation_context(user_id, message_limit)
        if chat_context:
            context_parts.append(f"Recent Conversation:\n{chat_context}")
        
        return "\n\n".join(context_parts)
    
    # ==================== SAVE OPERATIONS ====================
    
    def save_user_message(self, user_id: str, content: str) -> bool:
        """Lưu tin nhắn của user (vào MongoDB)"""
        message = ChatMessage(role=MessageRole.USER, content=content)
        return self.db.add_message_to_history(user_id, message)
    
    def save_assistant_message(self, user_id: str, content: str) -> bool:
        """Lưu tin nhắn của assistant (vào MongoDB)"""
        message = ChatMessage(role=MessageRole.ASSISTANT, content=content)
        return self.db.add_message_to_history(user_id, message)
    
    async def save_user_knowledge(
        self,
        user_id: str,
        knowledge: str,
        category: Optional[str] = None
    ) -> str:
        """
        Lưu kiến thức về user (vào Semantic Memory)
        
        Args:
            user_id: ID của user
            knowledge: Nội dung kiến thức
            category: Category (optional)
        
        Returns:
            Memory ID
        """
        return await self.semantic_memory.save_user_knowledge(
            user_id=user_id,
            knowledge=knowledge,
            category=category
        )
    
    async def save_system_knowledge(
        self,
        knowledge: str,
        category: str
    ) -> str:
        """
        Lưu kiến thức hệ thống (vào Semantic Memory)
        
        Args:
            knowledge: Nội dung kiến thức
            category: Category
        
        Returns:
            Memory ID
        """
        return await self.semantic_memory.save_system_knowledge(
            knowledge=knowledge,
            category=category
        )
