from typing import Annotated, Optional, List
import logging
from semantic_kernel.functions import kernel_function

from services.mongodb_service import MongoDBService
from models import Product

logger = logging.getLogger(__name__)


class ProductPlugin:
    """
    Plugin để truy vấn thông tin sản phẩm từ MongoDB
    """
    
    def __init__(self, mongodb_service: MongoDBService):
        """
        Khởi tạo Product Plugin
        
        Args:
            mongodb_service: MongoDB service instance
        """
        self.db = mongodb_service
    
    @kernel_function(
        name="get_product_by_id",
        description="Lấy thông tin chi tiết của một sản phẩm theo ID"
    )
    def get_product_by_id(
        self,
        product_id: Annotated[str, "ID của sản phẩm cần tìm"]
    ) -> Annotated[str, "Thông tin sản phẩm"]:
        """
        Lấy thông tin sản phẩm theo ID
        
        Args:
            product_id: ID của sản phẩm
        
        Returns:
            String chứa thông tin sản phẩm
        """
        try:
            product = self.db.get_product(product_id)
            
            if not product:
                return f"Không tìm thấy sản phẩm có ID: {product_id}"
            
            return self._format_product(product)
        except Exception as e:
            logger.error(f"Error getting product by ID: {e}")
            return f"Lỗi khi lấy thông tin sản phẩm: {str(e)}"
    
    @kernel_function(
        name="search_products",
        description="Tìm kiếm sản phẩm theo từ khóa"
    )
    def search_products(
        self,
        query: Annotated[str, "Từ khóa tìm kiếm (tên hoặc mô tả sản phẩm)"]
    ) -> Annotated[str, "Danh sách sản phẩm tìm được"]:
        """
        Tìm kiếm sản phẩm theo từ khóa
        
        Args:
            query: Từ khóa tìm kiếm
        
        Returns:
            String chứa danh sách sản phẩm
        """
        try:
            products = self.db.search_products(query=query, limit=5)
            
            if not products:
                return f"Không tìm thấy sản phẩm nào với từ khóa: {query}"
            
            result = f"Tìm thấy {len(products)} sản phẩm:\n\n"
            for i, product in enumerate(products, 1):
                result += f"{i}. {self._format_product_short(product)}\n"
            
            return result
        except Exception as e:
            logger.error(f"Error searching products: {e}")
            return f"Lỗi khi tìm kiếm sản phẩm: {str(e)}"
    
    @kernel_function(
        name="get_products_by_category",
        description="Lấy danh sách sản phẩm theo danh mục"
    )
    def get_products_by_category(
        self,
        category: Annotated[str, "Tên danh mục sản phẩm"]
    ) -> Annotated[str, "Danh sách sản phẩm trong danh mục"]:
        """
        Lấy sản phẩm theo danh mục
        
        Args:
            category: Tên danh mục
        
        Returns:
            String chứa danh sách sản phẩm
        """
        try:
            products = self.db.get_products_by_category(category, limit=10)
            
            if not products:
                return f"Không có sản phẩm nào trong danh mục: {category}"
            
            result = f"Sản phẩm trong danh mục '{category}' ({len(products)} sản phẩm):\n\n"
            for i, product in enumerate(products, 1):
                result += f"{i}. {self._format_product_short(product)}\n"
            
            return result
        except Exception as e:
            logger.error(f"Error getting products by category: {e}")
            return f"Lỗi khi lấy sản phẩm theo danh mục: {str(e)}"
    
    @kernel_function(
        name="search_products_by_price_range",
        description="Tìm sản phẩm trong khoảng giá"
    )
    def search_products_by_price_range(
        self,
        min_price: Annotated[float, "Giá tối thiểu"],
        max_price: Annotated[float, "Giá tối đa"]
    ) -> Annotated[str, "Danh sách sản phẩm trong khoảng giá"]:
        """
        Tìm sản phẩm theo khoảng giá
        
        Args:
            min_price: Giá tối thiểu
            max_price: Giá tối đa
        
        Returns:
            String chứa danh sách sản phẩm
        """
        try:
            products = self.db.search_products(
                min_price=min_price,
                max_price=max_price,
                limit=10
            )
            
            if not products:
                return f"Không tìm thấy sản phẩm nào trong khoảng giá {min_price:,.0f} - {max_price:,.0f} VNĐ"
            
            result = f"Sản phẩm trong khoảng giá {min_price:,.0f} - {max_price:,.0f} VNĐ:\n\n"
            for i, product in enumerate(products, 1):
                result += f"{i}. {self._format_product_short(product)}\n"
            
            return result
        except Exception as e:
            logger.error(f"Error searching products by price range: {e}")
            return f"Lỗi khi tìm sản phẩm theo giá: {str(e)}"
    
    @kernel_function(
        name="list_all_products",
        description="Liệt kê toàn bộ sản phẩm có sẵn trong hệ thống. Sử dụng khi khách hỏi 'có những sản phẩm gì', 'toàn bộ sản phẩm', 'tất cả sản phẩm'"
    )
    def list_all_products(self) -> Annotated[str, "Danh sách tất cả sản phẩm"]:
        """
        Liệt kê tất cả sản phẩm có sẵn
        
        Returns:
            String chứa danh sách tất cả sản phẩm
        """
        try:
            # Lấy tất cả sản phẩm (không filter)
            products = self.db.search_products(limit=50)
            
            if not products:
                return "Hiện tại chưa có sản phẩm nào trong hệ thống."
            
            # Group by category
            products_by_category = {}
            for product in products:
                category = product.category
                if category not in products_by_category:
                    products_by_category[category] = []
                products_by_category[category].append(product)
            
            # Format output
            result = f"📦 DANH SÁCH TẤT CẢ SẢN PHẨM (Tổng: {len(products)} sản phẩm)\n"
            result += "=" * 60 + "\n\n"
            
            for category, prods in products_by_category.items():
                result += f"🏷️ {category.upper()} ({len(prods)} sản phẩm):\n"
                for i, product in enumerate(prods, 1):
                    result += f"  {i}. {product.name}\n"
                    result += f"     💰 Giá: {product.price:,.0f} VNĐ | 📦 Còn: {product.stock}\n"
                    result += f"     🔖 ID: {product.product_id}\n"
                result += "\n"
            
            return result
        except Exception as e:
            logger.error(f"Error listing all products: {e}")
            return f"Lỗi khi liệt kê sản phẩm: {str(e)}"
    
    @kernel_function(
        name="get_available_categories",
        description="Lấy danh sách tất cả các danh mục sản phẩm có sẵn. Hữu ích khi khách hỏi 'có những loại sản phẩm gì', 'danh mục nào'"
    )
    def get_available_categories(self) -> Annotated[str, "Danh sách các danh mục"]:
        """
        Lấy danh sách các danh mục sản phẩm
        
        Returns:
            String chứa danh sách danh mục
        """
        try:
            # Lấy tất cả sản phẩm và extract categories
            products = self.db.search_products(limit=100)
            
            if not products:
                return "Hiện tại chưa có sản phẩm nào."
            
            # Get unique categories with counts
            category_counts = {}
            for product in products:
                category = product.category
                category_counts[category] = category_counts.get(category, 0) + 1
            
            result = "📋 CÁC DANH MỤC SẢN PHẨM CÓ SẴN:\n"
            result += "=" * 40 + "\n\n"
            
            for i, (category, count) in enumerate(category_counts.items(), 1):
                result += f"{i}. {category}: {count} sản phẩm\n"
            
            result += "\nBạn có thể hỏi tôi về bất kỳ danh mục nào ở trên!"
            
            return result
        except Exception as e:
            logger.error(f"Error getting categories: {e}")
            return f"Lỗi khi lấy danh mục: {str(e)}"
    
    def _format_product(self, product: Product) -> str:
        """Format thông tin chi tiết sản phẩm"""
        specs = "\n".join([f"  - {key}: {value}" for key, value in product.specifications.items()])
        
        return (
            f"Sản phẩm: {product.name}\n"
            f"ID: {product.product_id}\n"
            f"Danh mục: {product.category}\n"
            f"Giá: {product.price:,.0f} VNĐ\n"
            f"Tồn kho: {product.stock} sản phẩm\n"
            f"Mô tả: {product.description}\n"
            f"Thông số kỹ thuật:\n{specs if specs else '  Không có'}"
        )
    
    def _format_product_short(self, product: Product) -> str:
        """Format thông tin ngắn gọn của sản phẩm"""
        return (
            f"{product.name} - {product.price:,.0f} VNĐ\n"
            f"   ID: {product.product_id} | Danh mục: {product.category} | "
            f"Tồn kho: {product.stock}"
        )
