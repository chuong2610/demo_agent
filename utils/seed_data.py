# Demo Data Seeder
# Script để seed dữ liệu mẫu vào MongoDB

import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from services import MongoDBService
from models import User, Product
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def seed_users(db: MongoDBService):
    """Tạo dữ liệu user mẫu"""
    users = [
        User(user_id="user_001", username="Nguyen Van A", email="vana@example.com"),
        User(user_id="user_002", username="Tran Thi B", email="thib@example.com"),
        User(user_id="user_003", username="Le Van C", email="vanc@example.com"),
    ]
    
    for user in users:
        try:
            db.create_user(user)
            logger.info(f"Created user: {user.username}")
        except Exception as e:
            logger.warning(f"User {user.username} might already exist: {e}")


def seed_products(db: MongoDBService):
    """Tạo dữ liệu sản phẩm mẫu"""
    products = [
        Product(
            product_id="prod_001",
            name="iPhone 15 Pro Max",
            description="Điện thoại thông minh cao cấp từ Apple với chip A17 Pro",
            price=29990000,
            category="Điện thoại",
            stock=50,
            specifications={
                "Màn hình": "6.7 inch Super Retina XDR",
                "Chip": "Apple A17 Pro",
                "RAM": "8GB",
                "Bộ nhớ": "256GB",
                "Camera": "48MP + 12MP + 12MP"
            }
        ),
        Product(
            product_id="prod_002",
            name="Samsung Galaxy S24 Ultra",
            description="Flagship Android với bút S Pen và camera 200MP",
            price=27990000,
            category="Điện thoại",
            stock=30,
            specifications={
                "Màn hình": "6.8 inch Dynamic AMOLED 2X",
                "Chip": "Snapdragon 8 Gen 3",
                "RAM": "12GB",
                "Bộ nhớ": "256GB",
                "Camera": "200MP + 50MP + 12MP + 10MP"
            }
        ),
        Product(
            product_id="prod_003",
            name="MacBook Pro 16 inch M3 Max",
            description="Laptop chuyên nghiệp cho developers và creators",
            price=89990000,
            category="Laptop",
            stock=15,
            specifications={
                "Màn hình": "16 inch Liquid Retina XDR",
                "Chip": "Apple M3 Max",
                "RAM": "36GB",
                "Ổ cứng": "1TB SSD",
                "GPU": "40-core"
            }
        ),
        Product(
            product_id="prod_004",
            name="Dell XPS 15",
            description="Laptop cao cấp cho doanh nhân",
            price=42990000,
            category="Laptop",
            stock=20,
            specifications={
                "Màn hình": "15.6 inch 4K OLED",
                "CPU": "Intel Core i7-13700H",
                "RAM": "16GB",
                "Ổ cứng": "512GB SSD",
                "GPU": "NVIDIA RTX 4050"
            }
        ),
        Product(
            product_id="prod_005",
            name="iPad Pro 12.9 inch M2",
            description="Máy tính bảng chuyên nghiệp với chip M2",
            price=31990000,
            category="Máy tính bảng",
            stock=25,
            specifications={
                "Màn hình": "12.9 inch Liquid Retina XDR",
                "Chip": "Apple M2",
                "RAM": "8GB",
                "Bộ nhớ": "256GB",
                "Kết nối": "Wi-Fi 6E + 5G"
            }
        ),
        Product(
            product_id="prod_006",
            name="AirPods Pro 2",
            description="Tai nghe không dây chống ồn chủ động",
            price=5990000,
            category="Phụ kiện",
            stock=100,
            specifications={
                "Chip": "H2",
                "Chống ồn": "Active Noise Cancellation",
                "Pin": "6 giờ (ANC bật)",
                "Kết nối": "Bluetooth 5.3"
            }
        ),
        Product(
            product_id="prod_007",
            name="Sony WH-1000XM5",
            description="Tai nghe over-ear chống ồn hàng đầu",
            price=8990000,
            category="Phụ kiện",
            stock=40,
            specifications={
                "Chống ồn": "Industry Leading ANC",
                "Pin": "30 giờ",
                "Driver": "30mm",
                "Kết nối": "Bluetooth 5.2, LDAC"
            }
        ),
        Product(
            product_id="prod_008",
            name="Apple Watch Series 9",
            description="Đồng hồ thông minh với chip S9 mới",
            price=10990000,
            category="Đồng hồ thông minh",
            stock=60,
            specifications={
                "Màn hình": "1.9 inch Always-On Retina",
                "Chip": "S9 SiP",
                "Cảm biến": "ECG, SpO2, Temperature",
                "Pin": "18 giờ"
            }
        ),
    ]
    
    for product in products:
        try:
            db.create_product(product)
            logger.info(f"Created product: {product.name}")
        except Exception as e:
            logger.warning(f"Product {product.name} might already exist: {e}")


def seed_knowledge_base(db: MongoDBService):
    """Tạo dữ liệu knowledge base mẫu"""
    
    # System knowledge
    system_knowledge = [
        ("Chúng tôi là cửa hàng công nghệ hàng đầu Việt Nam, chuyên cung cấp các sản phẩm điện tử chính hãng.", "general"),
        ("Chính sách bảo hành: 12 tháng cho điện thoại, 24 tháng cho laptop.", "policy"),
        ("Miễn phí giao hàng toàn quốc cho đơn hàng trên 5 triệu đồng.", "shipping"),
        ("Hỗ trợ trả góp 0% lãi suất qua thẻ tín dụng.", "payment"),
        ("Đổi trả trong 7 ngày nếu sản phẩm có lỗi từ nhà sản xuất.", "policy"),
    ]
    
    for knowledge, category in system_knowledge:
        try:
            db.save_system_knowledge(knowledge, category)
            logger.info(f"Added system knowledge: {category}")
        except Exception as e:
            logger.warning(f"Error adding system knowledge: {e}")
    
    # User knowledge examples
    user_knowledge = [
        ("user_001", "Khách hàng quan tâm đến iPhone và MacBook"),
        ("user_001", "Đã mua iPhone 14 Pro vào tháng trước"),
        ("user_002", "Thích sản phẩm Samsung, đặc biệt là dòng Galaxy S"),
        ("user_003", "Đang tìm laptop cho công việc lập trình"),
    ]
    
    for user_id, knowledge in user_knowledge:
        try:
            db.save_user_knowledge(user_id, knowledge)
            logger.info(f"Added user knowledge for: {user_id}")
        except Exception as e:
            logger.warning(f"Error adding user knowledge: {e}")


def main():
    """Main seeder function"""
    logger.info("Starting data seeding...")
    
    config = Config()
    db = MongoDBService(
        connection_string=config.MONGODB_CONNECTION_STRING,
        database_name=config.MONGODB_DATABASE
    )
    
    try:
        # Seed data
        seed_users(db)
        seed_products(db)
        seed_knowledge_base(db)
        
        logger.info("Data seeding completed successfully!")
    
    except Exception as e:
        logger.error(f"Error during seeding: {e}", exc_info=True)
    
    finally:
        db.close()


if __name__ == "__main__":
    main()
