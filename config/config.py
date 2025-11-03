import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Configuration class cho application"""
    
    # MongoDB
    MONGODB_CONNECTION_STRING = os.getenv("MONGODB_CONNECTION_STRING", "mongodb://localhost:27017/")
    MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "semantic_kernel_demo")
    
    # Google Gemini
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
    
    # Weather API
    WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")
    
    # Chat Settings
    CHAT_HISTORY_LIMIT = int(os.getenv("CHAT_HISTORY_LIMIT", "10"))
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "2048"))
    TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))
    
    # Semantic Memory Settings - In-Memory (VolatileMemoryStore)
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/embedding-001")  # Google embedding model
    MEMORY_COLLECTION = os.getenv("MEMORY_COLLECTION", "knowledge_base")
    MEMORY_RELEVANCE_SCORE = float(os.getenv("MEMORY_RELEVANCE_SCORE", "0.7"))
    
    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    @classmethod
    def validate(cls):
        """Kiểm tra các config bắt buộc"""
        if not cls.GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY is required")
        
        if not cls.MONGODB_CONNECTION_STRING:
            raise ValueError("MONGODB_CONNECTION_STRING is required")
