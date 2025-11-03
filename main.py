import asyncio
import logging
from typing import Optional
from datetime import datetime

from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.google.google_ai import GoogleAIChatCompletion
from semantic_kernel.connectors.ai.function_choice_behavior import FunctionChoiceBehavior
from semantic_kernel.contents.chat_history import ChatHistory as SKChatHistory
from semantic_kernel.contents import ChatMessageContent, AuthorRole

from config import Config
from services import MongoDBService, MemoryService, SemanticMemoryService
from plugins import WeatherPlugin, ProductPlugin
from models import User

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SemanticKernelChatBot:
    """
    ChatBot sử dụng Semantic Kernel với Gemini
    """
    
    def __init__(self, config: Config):
        """
        Khởi tạo ChatBot
        
        Args:
            config: Configuration object
        """
        self.config = config
        
        # Validate config
        config.validate()
        
        # Initialize MongoDB
        self.db_service = MongoDBService(
            connection_string=config.MONGODB_CONNECTION_STRING,
            database_name=config.MONGODB_DATABASE
        )
        
        # Initialize Semantic Memory Service (VolatileMemoryStore - in-memory)
        self.semantic_memory_service = SemanticMemoryService(
            google_api_key=config.GOOGLE_API_KEY,
            collection_name=config.MEMORY_COLLECTION,
            embedding_model=config.EMBEDDING_MODEL
        )
        
        # Initialize Memory Service (combines MongoDB + Semantic Memory)
        self.memory_service = MemoryService(
            mongodb_service=self.db_service,
            semantic_memory_service=self.semantic_memory_service
        )
        
        # Initialize Semantic Kernel
        self.kernel = Kernel()
        
        # Add Gemini AI Service
        self.chat_service = GoogleAIChatCompletion(
            gemini_model_id=config.GEMINI_MODEL,
            api_key=config.GOOGLE_API_KEY
        )
        self.kernel.add_service(self.chat_service)
        
        # Add Plugins
        self._setup_plugins()
        
        logger.info("SemanticKernelChatBot initialized successfully")
    
    def _setup_plugins(self):
        """Setup các plugins cho Semantic Kernel"""
        # Weather Plugin
        weather_plugin = WeatherPlugin(api_key=self.config.WEATHER_API_KEY)
        self.kernel.add_plugin(weather_plugin, plugin_name="weather")
        
        # Product Plugin
        product_plugin = ProductPlugin(mongodb_service=self.db_service)
        self.kernel.add_plugin(product_plugin, plugin_name="product")
        
        logger.info("Plugins added to kernel")
    
    def get_or_create_user(self, user_id: str, username: str) -> User:
        """
        Lấy hoặc tạo user mới
        
        Args:
            user_id: ID của user
            username: Tên user
        
        Returns:
            User object
        """
        user = self.db_service.get_user(user_id)
        if not user:
            user = User(user_id=user_id, username=username)
            self.db_service.create_user(user)
            logger.info(f"Created new user: {user_id}")
        return user
    
    async def chat(
        self,
        user_id: str,
        user_message: str,
        username: str = "User"
    ) -> str:
        """
        Xử lý tin nhắn chat
        
        Args:
            user_id: ID của user
            user_message: Nội dung tin nhắn
            username: Tên user
        
        Returns:
            Phản hồi từ chatbot
        """
        try:
            # Ensure user exists
            self.get_or_create_user(user_id, username)
            
            # Save user message
            self.memory_service.save_user_message(user_id, user_message)
            
            # Get chat history
            recent_messages = self.memory_service.get_formatted_messages(
                user_id,
                message_limit=self.config.CHAT_HISTORY_LIMIT
            )
            
            # Build chat history for Semantic Kernel
            chat_history = SKChatHistory()
            
            # Add system message with context (base instructions)
            system_context = self._build_system_context(user_id, user_message)
            
            # Get semantic knowledge based on current message
            system_knowledge = await self.memory_service.get_system_context(
                current_message=user_message
            )
            if system_knowledge:
                system_context += f"\n\n{system_knowledge}"
            
            user_knowledge = await self.memory_service.get_user_context(
                user_id=user_id,
                current_message=user_message
            )
            if user_knowledge:
                system_context += f"\n\n{user_knowledge}"

            print("System Context:\n", system_context)      
            
            chat_history.add_system_message(system_context)
            
            # Add previous messages
            for msg in recent_messages[:-1]:  # Exclude the last message (current user message)
                if msg["role"] == "user":
                    chat_history.add_user_message(msg["content"])
                elif msg["role"] == "assistant":
                    chat_history.add_assistant_message(msg["content"])
            
            # Add current user message
            chat_history.add_user_message(user_message)
            
            # Configure function calling
            execution_settings = self.chat_service.get_prompt_execution_settings_class()(
                max_tokens=self.config.MAX_TOKENS,
                temperature=self.config.TEMPERATURE,
                function_choice_behavior=FunctionChoiceBehavior.Auto()
            )
            
            # Get response from Gemini
            response = await self.chat_service.get_chat_message_content(
                chat_history=chat_history,
                settings=execution_settings,
                kernel=self.kernel
            )
            
            assistant_message = str(response)
            
            # Save assistant response
            self.memory_service.save_assistant_message(user_id, assistant_message)
            
            # Extract and save user knowledge from conversation
            await self._extract_and_save_user_knowledge(user_id, user_message, assistant_message)
            
            logger.info(f"Chat completed for user: {user_id}")
            return assistant_message
            
        except Exception as e:
            logger.error(f"Error in chat: {e}", exc_info=True)
            return f"Xin lỗi, đã có lỗi xảy ra: {str(e)}"
    
    def _build_system_context(self, user_id: str, user_message: str = "") -> str:
        """
        Xây dựng system context từ knowledge base
        
        Args:
            user_id: ID của user
            user_message: Tin nhắn hiện tại (để tìm kiếm semantic)
        
        Returns:
            System context string
        """
        context_parts = [
            "Bạn là một trợ lý AI thông minh và hữu ích.",
            "Bạn có thể:",
            "- Trả lời câu hỏi về sản phẩm",
            "- Cung cấp thông tin thời tiết",
            "- Tư vấn và hỗ trợ khách hàng",
            "",
            "Hãy trả lời một cách tự nhiên, thân thiện và chính xác."
        ]
        
        # Note: get_system_context và get_user_context là async
        # Sẽ được gọi trong async context ở hàm chat()
        
        return "\n".join(context_parts)
    
    async def _extract_and_save_user_knowledge(
        self,
        user_id: str,
        user_message: str,
        assistant_message: str
    ):
        """
        Tự động extract và lưu thông tin về user từ cuộc hội thoại
        Sử dụng LLM để phân tích xem có thông tin gì đáng lưu không
        
        Args:
            user_id: ID của user
            user_message: Tin nhắn của user
            assistant_message: Phản hồi của assistant
        """
        try:
            # Prompt để extract knowledge
            extraction_prompt = f"""Phân tích đoạn hội thoại sau và trích xuất các thông tin quan trọng về người dùng (nếu có).

Hội thoại:
User: {user_message}
Assistant: {assistant_message}

Hãy xác định xem có thông tin nào về người dùng cần lưu lại không, ví dụ:
- Sở thích, preferences (thích/không thích gì)
- Thông tin cá nhân (tên, tuổi, nghề nghiệp, địa chỉ)
- Ngân sách, khả năng chi trả
- Lịch sử mua hàng, sản phẩm đã quan tâm
- Nhu cầu, mục đích sử dụng
- Bất kỳ thông tin có giá trị nào khác

Nếu KHÔNG có thông tin gì đáng lưu, trả về: "NONE"

Nếu CÓ thông tin đáng lưu, trả về theo format (có thể nhiều mục):
---
KNOWLEDGE: <mô tả ngắn gọn thông tin>
CATEGORY: <preference|personal|budget|purchase_history|needs|other>
---
KNOWLEDGE: <thông tin tiếp theo nếu có>
CATEGORY: <category tương ứng>
---

Ví dụ:
---
KNOWLEDGE: Khách hàng cao 1m75, nặng 70kg
CATEGORY: personal
---
KNOWLEDGE: Muốn mua giày chạy bộ
CATEGORY: needs
---

Lưu ý: Tách riêng từng loại thông tin thành các mục độc lập."""

            # Create temporary chat history for extraction
            extraction_history = SKChatHistory()
            extraction_history.add_user_message(extraction_prompt)
            
            # Get extraction result
            extraction_settings = self.chat_service.get_prompt_execution_settings_class()(
                max_tokens=300,  # Increased for multiple items
                temperature=0.3  # Lower temperature for more consistent extraction
            )
            
            extraction_response = await self.chat_service.get_chat_message_content(
                chat_history=extraction_history,
                settings=extraction_settings,
                kernel=self.kernel
            )
            
            extraction_result = str(extraction_response).strip()
            
            # Parse and save if knowledge found
            if extraction_result != "NONE" and "KNOWLEDGE:" in extraction_result:
                # Split by separator "---" to get multiple knowledge items
                knowledge_blocks = extraction_result.split("---")
                
                saved_count = 0
                for block in knowledge_blocks:
                    if not block.strip():
                        continue
                    
                    lines = block.strip().split("\n")
                    knowledge_text = None
                    category = "other"
                    
                    for line in lines:
                        line = line.strip()
                        if line.startswith("KNOWLEDGE:"):
                            knowledge_text = line.replace("KNOWLEDGE:", "").strip()
                        elif line.startswith("CATEGORY:"):
                            category = line.replace("CATEGORY:", "").strip()
                    
                    if knowledge_text:
                        # Find and delete similar existing knowledge (to avoid conflicts)
                        similar_ids = await self.semantic_memory_service.find_user_knowledge_ids(
                            user_id=user_id,
                            query=knowledge_text,
                            category=category,
                            limit=3,
                            relevance_score=0.8
                        )
                        
                        if similar_ids:
                            logger.info(f"Found {len(similar_ids)} similar items, deleting old data...")
                            await self.semantic_memory_service.delete_user_knowledge_by_ids(similar_ids)
                        
                        # Save new knowledge
                        memory_id = await self.semantic_memory_service.save_user_knowledge(
                            user_id=user_id,
                            knowledge=knowledge_text,
                            category=category,
                            metadata={"extracted_from": "conversation"}
                        )
                        logger.info(f"Auto-saved user knowledge ({category}): {knowledge_text[:60]}...")
                        saved_count += 1
                
                if saved_count > 0:
                    logger.info(f"Total auto-saved: {saved_count} knowledge items")
            
        except Exception as e:
            logger.warning(f"Could not extract user knowledge: {e}")
    
    def close(self):
        """Đóng các kết nối"""
        self.db_service.close()
        logger.info("ChatBot closed")


async def seed_if_needed(chatbot: SemanticKernelChatBot):
    """Seed semantic memory nếu chưa có data (VolatileMemoryStore)"""
    try:
        # Check if already seeded
        results = await chatbot.semantic_memory_service.get_all_system_knowledge(limit=1)
        if results:
            logger.info("✓ Semantic memory already has data")
            return
        
        logger.info("⚠️ Semantic memory is empty, seeding initial data...")
        
        # Seed basic system knowledge
        basic_knowledge = [
            {
                "knowledge": "Chính sách bảo hành: 12 tháng cho điện thoại, 24 tháng cho laptop. Bảo hành chính hãng, đổi mới trong 30 ngày đầu.",
                "category": "policy"
            },
            {
                "knowledge": "Miễn phí giao hàng toàn quốc cho đơn hàng trên 5 triệu đồng. Giao hàng nhanh 2-3 ngày.",
                "category": "shipping"
            },
            {
                "knowledge": "Hỗ trợ trả góp 0% lãi suất qua thẻ tín dụng cho đơn hàng từ 3 triệu trở lên.",
                "category": "payment"
            },
            {
                "knowledge": "Đổi trả sản phẩm trong vòng 7 ngày nếu còn nguyên vẹn, chưa sử dụng.",
                "category": "policy"
            },
            {
                "knowledge": "Chúng tôi là đại lý chính thức của Apple, Samsung, Dell, HP. Sản phẩm chính hãng 100%.",
                "category": "general"
            },
        ]
        
        for item in basic_knowledge:
            await chatbot.semantic_memory_service.save_system_knowledge(
                knowledge=item["knowledge"],
                category=item["category"]
            )
        
        logger.info("✓ Seeded %d system knowledge items", len(basic_knowledge))
    except Exception as e:
        logger.warning("Could not seed semantic memory: %s", e)


async def main():
    """Main function để test chatbot"""
    # Load config
    config = Config()
    
    # Initialize chatbot
    chatbot = SemanticKernelChatBot(config)
    
    # Auto-seed if needed (since using VolatileMemoryStore)
    await seed_if_needed(chatbot)
    
    # Test user
    user_id = "test_user_001"
    username = "Nguyen Van A"
    
    print("=" * 60)
    print("SEMANTIC KERNEL CHATBOT DEMO")
    print("=" * 60)
    print("Gõ 'exit' hoặc 'quit' để thoát")
    print("=" * 60)
    
    try:
        while True:
            # Get user input
            user_input = input(f"\n{username}: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ["exit", "quit", "bye"]:
                print("\nTạm biệt!")
                break
            
            # Get response
            print(f"\nBot: ", end="", flush=True)
            response = await chatbot.chat(user_id, user_input, username)
            print(response)
    
    except KeyboardInterrupt:
        print("\n\nĐã dừng chatbot.")
    
    finally:
        chatbot.close()


if __name__ == "__main__":
    asyncio.run(main())
