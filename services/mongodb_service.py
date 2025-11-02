from typing import List, Optional, Dict, Any
from pymongo import MongoClient
from pymongo.database import Database 
from pymongo.collection import Collection 
from datetime import datetime
import logging

from models import User, ChatHistory, ChatMessage, Product

logger = logging.getLogger(__name__)


class MongoDBService:
    """Service để quản lý kết nối và thao tác với MongoDB"""
    
    def __init__(self, connection_string: str, database_name: str):
        """
        Khởi tạo MongoDB service
        
        Args:
            connection_string: MongoDB connection string
            database_name: Tên database
        """
        self.client: MongoClient = MongoClient(connection_string)
        self.db: Database = self.client[database_name]
        
        # Collections
        self.users_collection: Collection = self.db["users"]
        self.chat_histories_collection: Collection = self.db["chat_histories"]
        self.products_collection: Collection = self.db["products"]
        self.knowledge_base_collection: Collection = self.db["knowledge_base"]
        
        # Tạo indexes
        self._create_indexes()
    
    def _create_indexes(self):
        """Tạo indexes cho collections"""
        self.users_collection.create_index("user_id", unique=True)
        self.chat_histories_collection.create_index("user_id", unique=True)
        self.products_collection.create_index("product_id", unique=True)
        self.products_collection.create_index("category")
        self.knowledge_base_collection.create_index("user_id")
    
    # ==================== USER OPERATIONS ====================
    
    def create_user(self, user: User) -> bool:
        """Tạo user mới"""
        try:
            self.users_collection.insert_one(user.to_dict())
            logger.info(f"Created user: {user.user_id}")
            return True
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            return False
    
    def get_user(self, user_id: str) -> Optional[User]:
        """Lấy thông tin user"""
        try:
            data = self.users_collection.find_one({"user_id": user_id})
            if data:
                return User.from_dict(data)
            return None
        except Exception as e:
            logger.error(f"Error getting user: {e}")
            return None
    
    def update_user(self, user: User) -> bool:
        """Cập nhật thông tin user"""
        try:
            user.updated_at = datetime.utcnow()
            result = self.users_collection.update_one(
                {"user_id": user.user_id},
                {"$set": user.to_dict()}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating user: {e}")
            return False
    
    # ==================== CHAT HISTORY OPERATIONS ====================
    
    def get_chat_history(self, user_id: str) -> Optional[ChatHistory]:
        """Lấy lịch sử chat của user"""
        try:
            data = self.chat_histories_collection.find_one({"user_id": user_id})
            if data:
                return ChatHistory.from_dict(data)
            # Nếu chưa có, tạo mới
            return ChatHistory(user_id=user_id)
        except Exception as e:
            logger.error(f"Error getting chat history: {e}")
            return ChatHistory(user_id=user_id)
    
    def save_chat_history(self, chat_history: ChatHistory) -> bool:
        """Lưu lịch sử chat"""
        try:
            chat_history.updated_at = datetime.utcnow()
            result = self.chat_histories_collection.update_one(
                {"user_id": chat_history.user_id},
                {"$set": chat_history.to_dict()},
                upsert=True
            )
            return True
        except Exception as e:
            logger.error(f"Error saving chat history: {e}")
            return False
    
    def add_message_to_history(self, user_id: str, message: ChatMessage) -> bool:
        """Thêm message vào lịch sử chat"""
        try:
            chat_history = self.get_chat_history(user_id)
            chat_history.add_message(message)
            return self.save_chat_history(chat_history)
        except Exception as e:
            logger.error(f"Error adding message to history: {e}")
            return False
    
    def get_recent_messages(self, user_id: str, limit: int = 10) -> List[ChatMessage]:
        """Lấy N tin nhắn gần nhất"""
        try:
            chat_history = self.get_chat_history(user_id)
            return chat_history.get_recent_messages(limit)
        except Exception as e:
            logger.error(f"Error getting recent messages: {e}")
            return []
    
    # ==================== PRODUCT OPERATIONS ====================
    
    def create_product(self, product: Product) -> bool:
        """Tạo sản phẩm mới"""
        try:
            self.products_collection.insert_one(product.to_dict())
            logger.info(f"Created product: {product.product_id}")
            return True
        except Exception as e:
            logger.error(f"Error creating product: {e}")
            return False
    
    def get_product(self, product_id: str) -> Optional[Product]:
        """Lấy thông tin sản phẩm theo ID"""
        try:
            data = self.products_collection.find_one({"product_id": product_id})
            if data:
                return Product.from_dict(data)
            return None
        except Exception as e:
            logger.error(f"Error getting product: {e}")
            return None
    
    def search_products(
        self,
        query: Optional[str] = None,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 10
    ) -> List[Product]:
        """Tìm kiếm sản phẩm theo các tiêu chí"""
        try:
            filters = {}
            
            if query:
                filters["$or"] = [
                    {"name": {"$regex": query, "$options": "i"}},
                    {"description": {"$regex": query, "$options": "i"}}
                ]
            
            if category:
                filters["category"] = category
            
            if min_price is not None or max_price is not None:
                price_filter = {}
                if min_price is not None:
                    price_filter["$gte"] = min_price
                if max_price is not None:
                    price_filter["$lte"] = max_price
                filters["price"] = price_filter
            
            cursor = self.products_collection.find(filters).limit(limit)
            products = [Product.from_dict(data) for data in cursor]
            return products
        except Exception as e:
            logger.error(f"Error searching products: {e}")
            return []
    
    def get_products_by_category(self, category: str, limit: int = 10) -> List[Product]:
        """Lấy sản phẩm theo danh mục"""
        return self.search_products(category=category, limit=limit)
    
    # ==================== KNOWLEDGE BASE OPERATIONS ====================
    
    def save_user_knowledge(self, user_id: str, knowledge: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Lưu kiến thức của user vào knowledge base"""
        try:
            document = {
                "user_id": user_id,
                "knowledge": knowledge,
                "metadata": metadata or {},
                "created_at": datetime.utcnow()
            }
            self.knowledge_base_collection.insert_one(document)
            return True
        except Exception as e:
            logger.error(f"Error saving user knowledge: {e}")
            return False
    
    def get_user_knowledge(self, user_id: str, limit: int = 10) -> List[str]:
        """Lấy kiến thức của user từ knowledge base"""
        try:
            cursor = self.knowledge_base_collection.find(
                {"user_id": user_id}
            ).sort("created_at", -1).limit(limit)
            
            return [doc["knowledge"] for doc in cursor]
        except Exception as e:
            logger.error(f"Error getting user knowledge: {e}")
            return []
    
    def save_system_knowledge(self, knowledge: str, category: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Lưu kiến thức hệ thống vào knowledge base"""
        try:
            document = {
                "user_id": "system",
                "category": category,
                "knowledge": knowledge,
                "metadata": metadata or {},
                "created_at": datetime.utcnow()
            }
            self.knowledge_base_collection.insert_one(document)
            return True
        except Exception as e:
            logger.error(f"Error saving system knowledge: {e}")
            return False
    
    def get_system_knowledge(self, category: Optional[str] = None, limit: int = 10) -> List[str]:
        """Lấy kiến thức hệ thống"""
        try:
            filters = {"user_id": "system"}
            if category:
                filters["category"] = category
            
            cursor = self.knowledge_base_collection.find(filters).limit(limit)
            return [doc["knowledge"] for doc in cursor]
        except Exception as e:
            logger.error(f"Error getting system knowledge: {e}")
            return []
    
    def close(self):
        """Đóng kết nối MongoDB"""
        self.client.close()
        logger.info("MongoDB connection closed")
