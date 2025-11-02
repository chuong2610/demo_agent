from datetime import datetime
from typing import Optional, Dict, Any, List


class Product:
    """Model đại diện cho sản phẩm trong hệ thống"""
    
    def __init__(
        self,
        product_id: str,
        name: str,
        description: str,
        price: float,
        category: str,
        stock: int = 0,
        images: Optional[List[str]] = None,
        specifications: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.product_id = product_id
        self.name = name
        self.description = description
        self.price = price
        self.category = category
        self.stock = stock
        self.images = images or []
        self.specifications = specifications or {}
        self.metadata = metadata or {}
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Chuyển đổi product thành dictionary"""
        return {
            "product_id": self.product_id,
            "name": self.name,
            "description": self.description,
            "price": self.price,
            "category": self.category,
            "stock": self.stock,
            "images": self.images,
            "specifications": self.specifications,
            "metadata": self.metadata,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
    
    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Product":
        """Tạo Product từ dictionary"""
        return Product(
            product_id=data.get("product_id"),
            name=data.get("name"),
            description=data.get("description"),
            price=data.get("price"),
            category=data.get("category"),
            stock=data.get("stock", 0),
            images=data.get("images", []),
            specifications=data.get("specifications", {}),
            metadata=data.get("metadata", {}),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at")
        )
