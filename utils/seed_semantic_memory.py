# Seed Semantic Memory
# Script để seed knowledge base vào Semantic Memory

import sys
import os
import asyncio

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from services import SemanticMemoryService
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def seed_system_knowledge(semantic_memory: SemanticMemoryService):
    """Seed kiến thức hệ thống vào Semantic Memory"""
    logger.info("Seeding system knowledge...")
    
    system_knowledge = [
        {
            "knowledge": "Chính sách bảo hành: 12 tháng cho điện thoại, 24 tháng cho laptop. Bảo hành chính hãng, đổi mới trong 30 ngày đầu nếu có lỗi từ nhà sản xuất.",
            "category": "policy"
        },
        {
            "knowledge": "Miễn phí giao hàng toàn quốc cho đơn hàng trên 5 triệu đồng. Giao hàng nhanh trong 2-3 ngày làm việc tại nội thành.",
            "category": "shipping"
        },
        {
            "knowledge": "Hỗ trợ trả góp 0% lãi suất qua thẻ tín dụng cho đơn hàng từ 3 triệu đồng trở lên. Thời gian trả góp linh hoạt từ 3-12 tháng.",
            "category": "payment"
        },
        {
            "knowledge": "Đổi trả sản phẩm trong vòng 7 ngày nếu sản phẩm còn nguyên vẹn, chưa sử dụng và có đầy đủ hóa đơn, phụ kiện.",
            "category": "policy"
        },
        {
            "knowledge": "Chúng tôi là đại lý chính thức của Apple, Samsung, Dell, HP. Tất cả sản phẩm đều chính hãng 100%, có tem chống hàng giả.",
            "category": "general"
        },
        {
            "knowledge": "Hỗ trợ khách hàng 24/7 qua hotline, email và chat online. Đội ngũ tư vấn chuyên nghiệp, nhiệt tình.",
            "category": "support"
        },
        {
            "knowledge": "Có chương trình thu cũ đổi mới cho các sản phẩm Apple, Samsung. Giá thu cũ cạnh tranh, quy trình nhanh chóng.",
            "category": "promotion"
        },
        {
            "knowledge": "Cung cấp dịch vụ setup máy miễn phí, cài đặt phần mềm cơ bản, hướng dẫn sử dụng cho khách hàng mới.",
            "category": "service"
        },
    ]
    
    for item in system_knowledge:
        try:
            memory_id = await semantic_memory.save_system_knowledge(
                knowledge=item["knowledge"],
                category=item["category"]
            )
            logger.info(f"✓ Saved: {item['category']} - {memory_id}")
        except Exception as e:
            logger.error(f"✗ Error saving system knowledge: {e}")
    
    logger.info(f"Seeded {len(system_knowledge)} system knowledge items")


async def seed_user_knowledge(semantic_memory: SemanticMemoryService):
    """Seed kiến thức user mẫu vào Semantic Memory"""
    logger.info("Seeding user knowledge...")
    
    user_knowledge = [
        {
            "user_id": "user_001",
            "knowledge": "Khách hàng rất thích sản phẩm Apple, đặc biệt là iPhone và MacBook. Luôn quan tâm đến công nghệ mới nhất.",
            "category": "preference"
        },
        {
            "user_id": "user_001",
            "knowledge": "Đã mua iPhone 15 Pro Max 256GB màu xanh dương vào ngày 15/10/2024. Rất hài lòng với sản phẩm.",
            "category": "purchase_history"
        },
        {
            "user_id": "user_001",
            "knowledge": "Ngân sách mua sắm thường trong khoảng 20-30 triệu đồng cho điện thoại, 80-100 triệu cho laptop.",
            "category": "budget"
        },
        {
            "user_id": "user_001",
            "knowledge": "Thích màu xanh dương và đen. Ưu tiên thiết kế sang trọng, hiện đại.",
            "category": "preference"
        },
        {
            "user_id": "user_002",
            "knowledge": "Khách hàng thích sản phẩm Android, đặc biệt là dòng Samsung Galaxy S series. Quan tâm đến camera và màn hình.",
            "category": "preference"
        },
        {
            "user_id": "user_002",
            "knowledge": "Đã mua Samsung Galaxy S23 Ultra vào tháng 3/2024. Đang tìm hiểu về S24 Ultra.",
            "category": "purchase_history"
        },
        {
            "user_id": "user_003",
            "knowledge": "Đang tìm laptop cho công việc lập trình. Cần màn hình lớn, RAM cao, CPU mạnh. Ưu tiên Dell hoặc Lenovo.",
            "category": "preference"
        },
        {
            "user_id": "user_003",
            "knowledge": "Ngân sách khoảng 40-50 triệu đồng cho laptop. Không quan tâm đến gaming.",
            "category": "budget"
        },
    ]
    
    for item in user_knowledge:
        try:
            memory_id = await semantic_memory.save_user_knowledge(
                user_id=item["user_id"],
                knowledge=item["knowledge"],
                category=item["category"]
            )
            logger.info(f"✓ Saved: {item['user_id']} - {item['category']} - {memory_id}")
        except Exception as e:
            logger.error(f"✗ Error saving user knowledge: {e}")
    
    logger.info(f"Seeded {len(user_knowledge)} user knowledge items")


async def main():
    """Main seeder function"""
    logger.info("=" * 60)
    logger.info("SEEDING SEMANTIC MEMORY")
    logger.info("=" * 60)
    
    config = Config()
    
    # Initialize Semantic Memory Service (VolatileMemoryStore - in-memory)
    semantic_memory = SemanticMemoryService(
        google_api_key=config.GOOGLE_API_KEY,
        collection_name=config.MEMORY_COLLECTION,
        embedding_model=config.EMBEDDING_MODEL
    )
    
    try:
        # Seed data
        await seed_system_knowledge(semantic_memory)
        print()
        await seed_user_knowledge(semantic_memory)
        
        logger.info("=" * 60)
        logger.info("✓ Semantic Memory seeding completed successfully!")
        logger.info("=" * 60)
        
        # Test search
        logger.info("\n🔍 Testing semantic search...")
        results = await semantic_memory.get_relevant_system_knowledge(
            query="chính sách bảo hành",
            limit=3
        )
        logger.info(f"Found {len(results)} relevant items for 'chính sách bảo hành':")
        for i, result in enumerate(results, 1):
            logger.info(f"  {i}. {result[:100]}...")
    
    except Exception as e:
        logger.error(f"✗ Error during seeding: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(main())
