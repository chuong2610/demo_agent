# Semantic Kernel Demo với Python, MongoDB và Gemini

Demo về việc sử dụng **Semantic Kernel** với Python, tích hợp **MongoDB** để lưu trữ dữ liệu và **Google Gemini** làm model AI.

## 🎯 Tính năng

- ✅ **Semantic Kernel** với Python
- ✅ **Google Gemini** làm AI model
- ✅ **MongoDB** để lưu trữ:
  - Thông tin user
  - Chat history theo từng user
  - Thông tin chi tiết sản phẩm
  - Knowledge base (hệ thống và user)
- ✅ **Chat History**: Tự động gửi 10 tin nhắn gần nhất
- ✅ **Memory System**:
  - Knowledge base hệ thống
  - Kiến thức lịch sử của từng user
- ✅ **Plugins**:
  - Weather Plugin: Lấy thông tin thời tiết
  - Product Plugin: Truy vấn thông tin sản phẩm từ MongoDB

## 📁 Cấu trúc dự án

```
agent/
├── config/              # Configuration files
│   ├── __init__.py
│   └── config.py
├── models/              # Data models
│   ├── __init__.py
│   ├── user.py
│   ├── chat_history.py
│   └── product.py
├── services/            # Business logic services
│   ├── __init__.py
│   ├── mongodb_service.py
│   └── memory_service.py
├── plugins/             # Semantic Kernel plugins
│   ├── __init__.py
│   ├── weather_plugin.py
│   └── product_plugin.py
├── utils/               # Utility scripts
│   └── seed_data.py     # Script seed dữ liệu mẫu
├── main.py              # Main application
├── requirements.txt     # Python dependencies
└── .env.example         # Environment variables template
```

## 🚀 Cài đặt

### 1. Yêu cầu hệ thống

- Python 3.9+
- MongoDB 4.4+
- Google API Key (Gemini)

### 2. Clone và cài đặt dependencies

```bash
# Di chuyển vào thư mục dự án
cd f:\dev\py\agent

# Cài đặt dependencies
pip install -r requirements.txt
```

### 3. Cấu hình môi trường

```bash
# Copy file .env.example thành .env
copy .env.example .env

# Chỉnh sửa file .env với thông tin của bạn
```

Cấu hình trong file `.env`:

```env
# MongoDB Configuration
MONGODB_CONNECTION_STRING=mongodb://localhost:27017/
MONGODB_DATABASE=semantic_kernel_demo

# Google Gemini API
GOOGLE_API_KEY=your_google_api_key_here
GEMINI_MODEL=gemini-1.5-pro

# Weather API (OpenWeatherMap - optional)
WEATHER_API_KEY=your_weather_api_key_here

# Chat Settings
CHAT_HISTORY_LIMIT=10
MAX_TOKENS=2048
TEMPERATURE=0.7

# Logging
LOG_LEVEL=INFO
```

### 4. Lấy Google API Key

1. Truy cập: https://makersuite.google.com/app/apikey
2. Tạo API key mới
3. Copy và paste vào file `.env`

### 5. Cài đặt MongoDB (nếu chưa có)

**Windows:**
```bash
# Download MongoDB Community Server từ: https://www.mongodb.com/try/download/community
# Hoặc sử dụng MongoDB Atlas (cloud): https://www.mongodb.com/cloud/atlas
```

**Hoặc sử dụng Docker:**
```bash
docker run -d -p 27017:27017 --name mongodb mongo:latest
```

### 6. Seed dữ liệu mẫu

```bash
# Chạy script để thêm dữ liệu mẫu vào MongoDB
python utils/seed_data.py
```

Script này sẽ tạo:
- 3 users mẫu
- 8 sản phẩm công nghệ (iPhone, Samsung, MacBook, laptop, tablet, tai nghe, đồng hồ)
- Knowledge base hệ thống (chính sách, vận chuyển, thanh toán)
- Knowledge base của user

## 💻 Sử dụng

### Chạy chatbot

```bash
python main.py
```

### Ví dụ tương tác

```
============================================================
SEMANTIC KERNEL CHATBOT DEMO
============================================================
Gõ 'exit' hoặc 'quit' để thoát
============================================================

Nguyen Van A: Xin chào! Cho tôi xem những điện thoại có giá dưới 30 triệu

Bot: Dưới đây là các sản phẩm điện thoại có giá dưới 30 triệu:

1. Samsung Galaxy S24 Ultra - 27,990,000 VNĐ
   ID: prod_002 | Danh mục: Điện thoại | Tồn kho: 30
   
2. iPhone 15 Pro Max - 29,990,000 VNĐ
   ID: prod_001 | Danh mục: Điện thoại | Tồn kho: 50

Nguyen Van A: Thời tiết Hà Nội hôm nay thế nào?

Bot: Thời tiết tại Hà Nội (dữ liệu mô phỏng):
- Nhiệt độ: 28°C (cảm giác như 30°C)
- Mô tả: Trời nắng, có mây
- Độ ẩm: 65%
- Tốc độ gió: 3.5 m/s
(Lưu ý: Đây là dữ liệu giả lập. Vui lòng cung cấp API key để lấy dữ liệu thực)

Nguyen Van A: Cho tôi xem thông tin chi tiết iPhone 15 Pro Max

Bot: Sản phẩm: iPhone 15 Pro Max
ID: prod_001
Danh mục: Điện thoại
Giá: 29,990,000 VNĐ
Tồn kho: 50 sản phẩm
Mô tả: Điện thoại thông minh cao cấp từ Apple với chip A17 Pro
Thông số kỹ thuật:
  - Màn hình: 6.7 inch Super Retina XDR
  - Chip: Apple A17 Pro
  - RAM: 8GB
  - Bộ nhớ: 256GB
  - Camera: 48MP + 12MP + 12MP
```

## 🔧 Các chức năng chính

### 1. MongoDB Service

- Quản lý users
- Lưu trữ và truy xuất chat history
- CRUD operations cho products
- Quản lý knowledge base (system & user)

### 2. Memory Service

- Lấy 10 tin nhắn gần nhất để gửi cho AI
- Xây dựng context từ knowledge base
- Kết hợp system knowledge và user knowledge

### 3. Weather Plugin

- Lấy thông tin thời tiết hiện tại
- Hỗ trợ OpenWeatherMap API
- Fallback to mock data nếu không có API key

### 4. Product Plugin

- Tìm kiếm sản phẩm theo từ khóa
- Lấy sản phẩm theo category
- Tìm sản phẩm theo khoảng giá
- Lấy thông tin chi tiết sản phẩm

## 🏗️ Kiến trúc

```
User Input
    ↓
Main Application (Semantic Kernel)
    ↓
Memory Service (Load context: 10 recent messages + knowledge base)
    ↓
Gemini AI (with Function Calling)
    ↓
Plugins (Weather, Product) ← → MongoDB
    ↓
Response to User
    ↓
Save to Chat History
```

## 📝 Mở rộng

### Thêm plugin mới

1. Tạo file plugin trong `plugins/`:

```python
from typing import Annotated
from semantic_kernel.functions import kernel_function

class MyPlugin:
    @kernel_function(
        name="my_function",
        description="Mô tả function"
    )
    def my_function(
        self,
        param: Annotated[str, "Mô tả parameter"]
    ) -> Annotated[str, "Mô tả return value"]:
        # Your logic here
        return "result"
```

2. Đăng ký plugin trong `main.py`:

```python
my_plugin = MyPlugin()
self.kernel.add_plugin(my_plugin, plugin_name="my_plugin")
```

### Thêm model mới

1. Tạo file trong `models/`:

```python
class MyModel:
    def __init__(self, ...):
        # Initialize
        
    def to_dict(self):
        # Convert to dictionary
        
    @staticmethod
    def from_dict(data):
        # Create from dictionary
```

2. Thêm operations vào `MongoDBService`

## 🐛 Troubleshooting

### Lỗi kết nối MongoDB

```bash
# Kiểm tra MongoDB đang chạy
# Windows
net start MongoDB

# Hoặc kiểm tra connection string trong .env
```

### Lỗi Google API

- Kiểm tra API key có đúng không
- Đảm bảo đã enable Gemini API
- Kiểm tra quota của API

## 📚 Tài liệu tham khảo

- [Semantic Kernel Documentation](https://learn.microsoft.com/en-us/semantic-kernel/)
- [Google Gemini API](https://ai.google.dev/)
- [MongoDB Python Driver](https://pymongo.readthedocs.io/)
- [OpenWeatherMap API](https://openweathermap.org/api)

## 📄 License

MIT License

## 👥 Author

Demo created for Semantic Kernel learning purposes.
