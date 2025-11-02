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
from services import MongoDBService, MemoryService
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
        
        # Initialize Memory Service
        self.memory_service = MemoryService(self.db_service)
        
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
            
            # Add system message with context
            system_context = self._build_system_context(user_id)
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
            
            logger.info(f"Chat completed for user: {user_id}")
            return assistant_message
            
        except Exception as e:
            logger.error(f"Error in chat: {e}", exc_info=True)
            return f"Xin lỗi, đã có lỗi xảy ra: {str(e)}"
    
    def _build_system_context(self, user_id: str) -> str:
        """
        Xây dựng system context từ knowledge base
        
        Args:
            user_id: ID của user
        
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
        
        # Add system knowledge
        system_knowledge = self.memory_service.get_system_context()
        if system_knowledge:
            context_parts.append(f"\n{system_knowledge}")
        
        # Add user knowledge
        user_knowledge = self.memory_service.get_user_context(user_id)
        if user_knowledge:
            context_parts.append(f"\n{user_knowledge}")
        
        return "\n".join(context_parts)
    
    def close(self):
        """Đóng các kết nối"""
        self.db_service.close()
        logger.info("ChatBot closed")


async def main():
    """Main function để test chatbot"""
    # Load config
    config = Config()
    
    # Initialize chatbot
    chatbot = SemanticKernelChatBot(config)
    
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
