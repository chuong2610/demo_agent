from typing import List, Optional, Dict, Any
import logging
from datetime import datetime
import chromadb

from semantic_kernel.connectors.ai.google.google_ai import GoogleAITextEmbedding
from semantic_kernel.connectors.chroma import ChromaStore

logger = logging.getLogger(__name__)


class SemanticMemoryService:
    """
    Service quản lý Semantic Memory cho knowledge base
    Sử dụng ChromaDB (persistent) thông qua Semantic Kernel ChromaStore
    
    Architecture:
    - ChromaDB PersistentClient: Disk-based vector storage
    - Google AI Embedding: models/embedding-001 (768 dims)
    - Semantic Kernel ChromaStore: Modern vector store interface
    - Direct dict-based records (simplified, no complex decorators)
    """
    
    def __init__(
        self,
        google_api_key: str,
        collection_name: str = "knowledge_base",
        embedding_model: str = "models/embedding-001",
        persist_directory: str = "./chroma_db"
    ):
        """
        Khởi tạo Semantic Memory Service với ChromaDB
        
        Args:
            google_api_key: Google API key cho embeddings
            collection_name: Tên collection trong ChromaDB
            embedding_model: Model embedding của Google (default: models/embedding-001)
            persist_directory: Thư mục lưu trữ ChromaDB data
        """
        self.collection_name = collection_name
        self.google_api_key = google_api_key
        self.embedding_model = embedding_model
        self.persist_directory = persist_directory
        
        # Initialize embedding generator
        self.embedding_generator = GoogleAITextEmbedding(
            embedding_model_id=embedding_model,
            api_key=google_api_key
        )
        
        # Initialize ChromaDB PersistentClient
        self.chroma_client = chromadb.PersistentClient(path=persist_directory)
        
        # Get or create collection directly from ChromaDB
        self.collection = self.chroma_client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "Knowledge base for semantic memory"}
        )
        
        logger.info(
            "SemanticMemoryService initialized - "
            "Collection: %s, "
            "Embedding: %s, "
            "Store: ChromaDB (persistent at %s)",
            collection_name,
            embedding_model,
            persist_directory
        )
    
    async def ensure_collection_exists(self):
        """
        Đảm bảo collection tồn tại trong ChromaDB
        Collection đã được tạo trong __init__ với get_or_create_collection
        """
        logger.info("Collection '%s' is ready (count: %d)", 
                    self.collection_name, 
                    self.collection.count())
    
    # ==================== SYSTEM KNOWLEDGE ====================
    
    async def save_system_knowledge(
        self,
        knowledge: str,
        category: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Lưu kiến thức hệ thống vào ChromaDB
        
        Args:
            knowledge: Nội dung kiến thức
            category: Danh mục (policy, shipping, payment, etc.)
            metadata: Metadata bổ sung
        
        Returns:
            Memory ID
        """
        try:
            timestamp = datetime.utcnow().timestamp()
            memory_id = f"system_{category}_{timestamp}"
            
            # Generate embedding using Google AI
            embedding_result = await self.embedding_generator.generate_embeddings([knowledge])
            embedding = embedding_result[0]
            
            # Prepare metadata
            meta = {
                "type": "system",
                "category": category,
                "created_at": datetime.utcnow().isoformat(),
                **(metadata or {})
            }
            
            # Add to ChromaDB collection
            self.collection.add(
                ids=[memory_id],
                embeddings=[embedding],
                documents=[knowledge],
                metadatas=[meta]
            )
            
            logger.info("Saved system knowledge: %s (category: %s)", memory_id, category)
            return memory_id
            
        except Exception as e:
            logger.error("Error saving system knowledge: %s", e)
            raise
    
    async def get_relevant_system_knowledge(
        self,
        query: str,
        category: Optional[str] = None,
        limit: int = 5,
        relevance_score: float = 0.7
    ) -> List[str]:
        """
        Tìm kiếm kiến thức hệ thống liên quan đến query
        
        Args:
            query: Query để tìm kiếm
            category: Filter theo category (optional)
            limit: Số lượng kết quả tối đa
            relevance_score: Ngưỡng relevance score (0-1, ChromaDB uses distance)
        
        Returns:
            List các kiến thức liên quan
        """
        try:
            # Generate query embedding
            query_embedding_result = await self.embedding_generator.generate_embeddings([query])
            query_embedding = query_embedding_result[0]
            
            # Build where filter - ChromaDB requires proper operators for multiple conditions
            if category:
                where_filter = {
                    "$and": [
                        {"type": {"$eq": "system"}},
                        {"category": {"$eq": category}}
                    ]
                }
            else:
                where_filter = {"type": {"$eq": "system"}}
            
            # Query ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=where_filter
            )
            
            # Extract documents (ChromaDB returns nested lists)
            if results and "documents" in results and results["documents"]:
                documents = results["documents"][0]  # First query's results
                distances = results["distances"][0] if "distances" in results else [0] * len(documents)
                
                # Filter by distance threshold (convert cosine similarity to distance threshold)
                # For L2 distance: smaller = more similar
                # relevance_score 0.7 ~ distance threshold ~0.8
                distance_threshold = 1.0 - relevance_score
                
                filtered_docs = [
                    doc for doc, dist in zip(documents, distances)
                    if dist <= distance_threshold
                ]
                
                return filtered_docs
            
            return []
            
        except Exception as e:
            logger.error("Error getting relevant system knowledge: %s", e)
            return []
    
    async def get_all_system_knowledge(self, limit: int = 20) -> List[str]:
        """
        Lấy tất cả kiến thức hệ thống
        
        Args:
            limit: Số lượng kết quả tối đa
        
        Returns:
            List kiến thức hệ thống
        """
        return await self.get_relevant_system_knowledge(
            query="chính sách hệ thống thông tin",
            limit=limit,
            relevance_score=0.0  # Lấy tất cả
        )
    
    # ==================== USER KNOWLEDGE ====================
    
    async def save_user_knowledge(
        self,
        user_id: str,
        knowledge: str,
        category: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Lưu kiến thức về user vào ChromaDB
        
        Args:
            user_id: ID của user
            knowledge: Nội dung kiến thức
            category: Danh mục (preference, history, etc.)
            metadata: Metadata bổ sung
        
        Returns:
            Memory ID
        """
        try:
            timestamp = datetime.utcnow().timestamp()
            memory_id = f"user_{user_id}_{timestamp}"
            category = category or "general"
            
            # Generate embedding
            embedding_result = await self.embedding_generator.generate_embeddings([knowledge])
            embedding = embedding_result[0]
            
            # Prepare metadata
            meta = {
                "type": "user",
                "user_id": user_id,
                "category": category,
                "created_at": datetime.utcnow().isoformat(),
                **(metadata or {})
            }
            
            # Add to ChromaDB
            self.collection.add(
                ids=[memory_id],
                embeddings=[embedding],
                documents=[knowledge],
                metadatas=[meta]
            )
            
            logger.info("Saved user knowledge: %s (user: %s, category: %s)", memory_id, user_id, category)
            return memory_id
            
        except Exception as e:
            logger.error("Error saving user knowledge: %s", e)
            raise
    
    async def get_relevant_user_knowledge(
        self,
        user_id: str,
        query: str,
        limit: int = 5,
        relevance_score: float = 0.7
    ) -> List[str]:
        """
        Tìm kiếm kiến thức về user liên quan đến query
        
        Args:
            user_id: ID của user
            query: Query để tìm kiếm
            limit: Số lượng kết quả tối đa
            relevance_score: Ngưỡng relevance score
        
        Returns:
            List các kiến thức liên quan về user
        """
        try:
            # Generate query embedding
            query_embedding_result = await self.embedding_generator.generate_embeddings([query])
            query_embedding = query_embedding_result[0]
            
            # Build filter: ChromaDB requires $and for multiple conditions
            where_filter = {
                "$and": [
                    {"type": {"$eq": "user"}},
                    {"user_id": {"$eq": user_id}}
                ]
            }
            
            # Query ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=where_filter
            )
            
            # Extract documents with distance filtering
            if results and "documents" in results and results["documents"]:
                documents = results["documents"][0]
                distances = results["distances"][0] if "distances" in results else [0] * len(documents)
                
                distance_threshold = 1.0 - relevance_score
                
                filtered_docs = [
                    doc for doc, dist in zip(documents, distances)
                    if dist <= distance_threshold
                ]
                
                return filtered_docs
            
            return []
            
        except Exception as e:
            logger.error("Error getting relevant user knowledge: %s", e)
            return []
    
    async def get_all_user_knowledge(
        self,
        user_id: str,
        limit: int = 10
    ) -> List[str]:
        """
        Lấy tất cả kiến thức về user
        
        Args:
            user_id: ID của user
            limit: Số lượng kết quả tối đa
        
        Returns:
            List kiến thức về user
        """
        return await self.get_relevant_user_knowledge(
            user_id=user_id,
            query="thông tin sở thích lịch sử mua hàng",
            limit=limit,
            relevance_score=0.0  # Lấy tất cả
        )
    
    # ==================== CONTEXT BUILDING ====================
    
    async def build_system_context(
        self,
        current_message: str,
        category: Optional[str] = None,
        limit: int = 5
    ) -> str:
        """
        Xây dựng system context dựa trên tin nhắn hiện tại
        Sẽ tìm kiếm semantic những kiến thức liên quan
        
        Args:
            current_message: Tin nhắn hiện tại của user
            category: Category filter (optional)
            limit: Số lượng knowledge items
        
        Returns:
            System context string
        """
        knowledge_items = await self.get_relevant_system_knowledge(
            query=current_message,
            category=category,
            limit=limit
        )
        
        if not knowledge_items:
            return ""
        
        context = "System Knowledge Base:\n" + "\n".join(f"- {item}" for item in knowledge_items)
        return context
    
    async def build_user_context(
        self,
        user_id: str,
        current_message: str,
        limit: int = 5
    ) -> str:
        """
        Xây dựng user context dựa trên tin nhắn hiện tại
        Sẽ tìm kiếm semantic những kiến thức liên quan về user
        
        Args:
            user_id: ID của user
            current_message: Tin nhắn hiện tại
            limit: Số lượng knowledge items
        
        Returns:
            User context string
        """
        knowledge_items = await self.get_relevant_user_knowledge(
            user_id=user_id,
            query=current_message,
            limit=limit
        )
        
        if not knowledge_items:
            return ""
        
        context = "User's previous information:\n" + "\n".join(f"- {item}" for item in knowledge_items)
        return context
    
    async def build_full_context(
        self,
        user_id: str,
        current_message: str,
        include_system: bool = True,
        include_user: bool = True,
        system_category: Optional[str] = None,
        limit: int = 5
    ) -> str:
        """
        Xây dựng full context từ semantic memory
        
        Args:
            user_id: ID của user
            current_message: Tin nhắn hiện tại
            include_system: Include system knowledge
            include_user: Include user knowledge
            system_category: Category filter cho system knowledge
            limit: Số lượng knowledge items mỗi loại
        
        Returns:
            Full context string
        """
        context_parts = []
        
        if include_system:
            system_ctx = await self.build_system_context(
                current_message=current_message,
                category=system_category,
                limit=limit
            )
            if system_ctx:
                context_parts.append(system_ctx)
        
        if include_user:
            user_ctx = await self.build_user_context(
                user_id=user_id,
                current_message=current_message,
                limit=limit
            )
            if user_ctx:
                context_parts.append(user_ctx)
        
        return "\n\n".join(context_parts)
    
    # ==================== UTILITY ====================
    
    async def delete_user_knowledge_by_ids(self, ids: List[str]):
        """
        Xóa user knowledge theo IDs
        
        Args:
            ids: List of memory IDs to delete
        """
        try:
            if ids:
                self.collection.delete(ids=ids)
                logger.info(f"Deleted {len(ids)} user knowledge items")
        except Exception as e:
            logger.error(f"Error deleting user knowledge: {e}")
            raise
    
    async def find_user_knowledge_ids(
        self,
        user_id: str,
        query: str,
        category: Optional[str] = None,
        limit: int = 5,
        relevance_score: float = 0.8
    ) -> List[str]:
        """
        Tìm IDs của user knowledge tương tự (để xóa/update)
        
        Args:
            user_id: ID của user
            query: Query để tìm kiếm
            category: Filter theo category
            limit: Số lượng kết quả tối đa
            relevance_score: Ngưỡng relevance score
        
        Returns:
            List các memory IDs
        """
        try:
            # Generate query embedding
            query_embedding_result = await self.embedding_generator.generate_embeddings([query])
            query_embedding = query_embedding_result[0]
            
            # Build filter
            where_clauses = [
                {"type": {"$eq": "user"}},
                {"user_id": {"$eq": user_id}}
            ]
            if category:
                where_clauses.append({"category": {"$eq": category}})
            
            where_filter = {"$and": where_clauses}
            
            # Query ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=where_filter
            )
            
            # Extract IDs with distance filtering
            if results and "ids" in results and results["ids"]:
                ids = results["ids"][0]
                distances = results["distances"][0] if "distances" in results else [0] * len(ids)
                
                distance_threshold = 1.0 - relevance_score
                
                filtered_ids = [
                    id for id, dist in zip(ids, distances)
                    if dist <= distance_threshold
                ]
                
                return filtered_ids
            
            return []
            
        except Exception as e:
            logger.error("Error finding user knowledge IDs: %s", e)
            return []
    
    async def clear_collection(self):
        """Xóa toàn bộ collection"""
        try:
            # Delete and recreate collection
            self.chroma_client.delete_collection(name=self.collection_name)
            self.collection = self.chroma_client.create_collection(
                name=self.collection_name,
                metadata={"description": "Knowledge base for semantic memory"}
            )
            logger.info("Collection cleared: %s", self.collection_name)
        except Exception as e:
            logger.error("Error clearing collection: %s", e)
            raise
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Lấy thống kê về collection"""
        try:
            count = self.collection.count()
            return {
                "collection_name": self.collection_name,
                "embedding_model": self.embedding_model,
                "embedding_dimensions": 768,
                "total_records": count,
                "persist_directory": self.persist_directory,
                "status": "active"
            }
        except Exception as e:
            logger.error("Error getting collection stats: %s", e)
            return {}
