# Kiến trúc và Flow của Dự án Semantic Kernel Chatbot

## 📋 Mục lục

1. [Tổng quan kiến trúc](#tổng-quan-kiến-trúc)
2. [Flow chính của hệ thống](#flow-chính-của-hệ-thống)
3. [Chi tiết từng component](#chi-tiết-từng-component)
4. [Luồng xử lý tin nhắn](#luồng-xử-lý-tin-nhắn)
5. [Memory System](#memory-system)
6. [Plugin System](#plugin-system)
7. [Sequence Diagrams](#sequence-diagrams)

---

## 🏗️ Tổng quan kiến trúc

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                           │
│                      (Console/Terminal)                          │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    MAIN APPLICATION                              │
│              (SemanticKernelChatBot)                            │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │           SEMANTIC KERNEL (Core)                        │   │
│  │  - Kernel                                               │   │
│  │  - Chat Service (Gemini)                               │   │
│  │  - Function Calling / Tool Use                         │   │
│  └─────────────────────────────────────────────────────────┘   │
└───┬────────────────────┬────────────────────┬───────────────────┘
    │                    │                    │
    ▼                    ▼                    ▼
┌─────────┐      ┌──────────────┐    ┌──────────────┐
│ PLUGINS │      │   SERVICES   │    │   MODELS     │
├─────────┤      ├──────────────┤    ├──────────────┤
│Weather  │      │MongoDB       │    │User          │
│Product  │      │Memory        │    │ChatHistory   │
└────┬────┘      └──────┬───────┘    │Product       │
     │                  │             │ChatMessage   │
     │                  │             │MessageRole   │
     │                  │             └──────────────┘
     │                  ▼
     │          ┌──────────────┐
     └─────────▶│   MongoDB    │
                │   Database   │
                └──────────────┘
                │
                ├─ users (collection)
                ├─ chat_histories (collection)
                ├─ products (collection)
                └─ knowledge_base (collection)
```

---

## 🔄 Flow chính của hệ thống

### 1. **Khởi tạo Application** (Initialization Flow)

```
START
  │
  ├─► Load Config from .env
  │    ├─ MONGODB_CONNECTION_STRING
  │    ├─ GOOGLE_API_KEY
  │    ├─ GEMINI_MODEL
  │    └─ Other settings
  │
  ├─► Initialize MongoDB Service
  │    ├─ Connect to MongoDB
  │    ├─ Get database instance
  │    ├─ Initialize collections (users, chat_histories, products, knowledge_base)
  │    └─ Create indexes
  │
  ├─► Initialize Memory Service
  │    └─ Pass MongoDB Service instance
  │
  ├─► Initialize Semantic Kernel
  │    ├─ Create Kernel instance
  │    ├─ Add Gemini Chat Service
  │    └─ Configure AI service
  │
  └─► Setup Plugins
       ├─ Weather Plugin → Register with kernel
       └─ Product Plugin → Register with kernel
```

### 2. **Chat Flow** (Main Conversation Flow)

```
User Input
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│ 1. PRE-PROCESSING                                       │
│    ├─ Get or create User                                │
│    ├─ Save user message to MongoDB                      │
│    └─ user_id: "user_001", message: "Thời tiết HN?"   │
└─────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│ 2. MEMORY RETRIEVAL (Memory Service)                   │
│    ├─ Get recent messages (10 messages)                │
│    │   └─ Query: chat_histories.find({user_id})        │
│    │       .sort(timestamp, -1).limit(10)              │
│    │                                                     │
│    ├─ Get system knowledge                             │
│    │   └─ Query: knowledge_base.find({user_id: "system"}) │
│    │       Returns: ["Chính sách bảo hành...",         │
│    │                 "Miễn phí giao hàng..."]          │
│    │                                                     │
│    └─ Get user knowledge                               │
│        └─ Query: knowledge_base.find({user_id})        │
│            Returns: ["Khách quan tâm iPhone...",       │
│                      "Đã mua iPhone 14..."]           │
└─────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│ 3. BUILD CONTEXT (Context Building)                    │
│                                                          │
│    System Message:                                       │
│    ┌──────────────────────────────────────────────┐    │
│    │ "Bạn là trợ lý AI..."                        │    │
│    │ System Knowledge:                             │    │
│    │   - Chính sách bảo hành: 12 tháng...        │    │
│    │   - Miễn phí giao hàng...                    │    │
│    │ User Knowledge:                               │    │
│    │   - Khách quan tâm iPhone...                 │    │
│    └──────────────────────────────────────────────┘    │
│                                                          │
│    Chat History (10 messages):                          │
│    ┌──────────────────────────────────────────────┐    │
│    │ User: "Có laptop nào tốt?"                   │    │
│    │ Assistant: "MacBook Pro M3..."               │    │
│    │ User: "Giá bao nhiêu?"                       │    │
│    │ Assistant: "89.990.000 VNĐ"                  │    │
│    │ ...                                           │    │
│    └──────────────────────────────────────────────┘    │
│                                                          │
│    Current Message:                                      │
│    ┌──────────────────────────────────────────────┐    │
│    │ User: "Thời tiết Hà Nội thế nào?"           │    │
│    └──────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│ 4. AI PROCESSING (Semantic Kernel + Gemini)            │
│                                                          │
│    ┌──────────────────────────────────────────────┐    │
│    │ Gemini receives:                             │    │
│    │  - System context                            │    │
│    │  - Chat history (10 messages)                │    │
│    │  - Current user message                      │    │
│    │  - Available functions (plugins):            │    │
│    │    * get_current_weather(location)           │    │
│    │    * get_product_by_id(product_id)          │    │
│    │    * search_products(query)                  │    │
│    │    * get_products_by_category(category)     │    │
│    │    * search_products_by_price_range(...)    │    │
│    └──────────────────────────────────────────────┘    │
│                                                          │
│    Gemini Decision:                                      │
│    ┌──────────────────────────────────────────────┐    │
│    │ "User muốn biết thời tiết"                  │    │
│    │ → FUNCTION CALL: get_current_weather()       │    │
│    │   Parameters: {location: "Hanoi"}            │    │
│    └──────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│ 5. PLUGIN EXECUTION (Weather Plugin)                    │
│                                                          │
│    Weather Plugin receives:                              │
│    ┌──────────────────────────────────────────────┐    │
│    │ location = "Hanoi"                           │    │
│    └──────────────────────────────────────────────┘    │
│    │                                                     │
│    ├─► Check if WEATHER_API_KEY exists                 │
│    │   └─ If YES → Call OpenWeatherMap API             │
│    │       └─ GET api.openweathermap.org/data/2.5/weather │
│    │           ?q=Hanoi&appid=xxx&units=metric&lang=vi │
│    │   └─ If NO → Return mock data                     │
│    │                                                     │
│    └─► Return formatted result:                         │
│        ┌──────────────────────────────────────────┐    │
│        │ "Thời tiết tại Hanoi:                   │    │
│        │  - Nhiệt độ: 28°C (cảm giác như 30°C)  │    │
│        │  - Mô tả: Trời nắng, có mây            │    │
│        │  - Độ ẩm: 65%                           │    │
│        │  - Tốc độ gió: 3.5 m/s"                │    │
│        └──────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│ 6. AI RESPONSE GENERATION                               │
│                                                          │
│    Gemini receives function result:                      │
│    ┌──────────────────────────────────────────────┐    │
│    │ Function: get_current_weather                │    │
│    │ Result: "Thời tiết tại Hanoi: 28°C..."     │    │
│    └──────────────────────────────────────────────┘    │
│    │                                                     │
│    └─► Gemini generates natural response:              │
│        ┌──────────────────────────────────────────┐    │
│        │ "Hôm nay thời tiết Hà Nội khá đẹp!     │    │
│        │  Nhiệt độ khoảng 28°C, trời nắng có    │    │
│        │  mây. Độ ẩm 65% và gió nhẹ 3.5 m/s.   │    │
│        │  Thích hợp để đi dạo ngoài trời! 🌤️"   │    │
│        └──────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│ 7. POST-PROCESSING & SAVE                              │
│    ├─ Save assistant response to MongoDB               │
│    │   └─ chat_histories.update({user_id},             │
│    │       {$push: {messages: {                        │
│    │         role: "assistant",                         │
│    │         content: "Hôm nay thời tiết...",          │
│    │         timestamp: now                             │
│    │       }}})                                         │
│    │                                                     │
│    └─ Return response to user                          │
└─────────────────────────────────────────────────────────┘
    │
    ▼
Display to User
```

---

## 📦 Chi tiết từng component

### 1. **Main Application** (`main.py`)

**Trách nhiệm:**
- Khởi tạo và orchestrate toàn bộ hệ thống
- Quản lý lifecycle của chatbot
- Điều phối giữa các services và plugins

**Các phương thức chính:**

```python
class SemanticKernelChatBot:
    def __init__(self, config):
        # Khởi tạo MongoDB, Memory Service, Kernel, Plugins
        pass
    
    async def chat(self, user_id, user_message, username):
        # Main flow xử lý tin nhắn
        # 1. Save user message
        # 2. Get chat history & context
        # 3. Build prompt with system context
        # 4. Call Gemini with function calling
        # 5. Save assistant response
        # 6. Return response
        pass
    
    def _build_system_context(self, user_id):
        # Xây dựng system context từ knowledge base
        # - System knowledge (chính sách, quy định)
        # - User knowledge (lịch sử, preferences)
        pass
```

### 2. **MongoDB Service** (`services/mongodb_service.py`)

**Trách nhiệm:**
- Quản lý kết nối MongoDB
- CRUD operations cho tất cả collections
- Data persistence layer

**Collections:**

```javascript
// 1. users
{
  user_id: "user_001",
  username: "Nguyen Van A",
  email: "vana@example.com",
  metadata: {},
  created_at: ISODate(),
  updated_at: ISODate()
}

// 2. chat_histories
{
  user_id: "user_001",
  messages: [
    {
      role: "user",
      content: "Xin chào",
      timestamp: ISODate(),
      metadata: {}
    },
    {
      role: "assistant",
      content: "Chào bạn! Tôi có thể giúp gì?",
      timestamp: ISODate(),
      metadata: {}
    }
  ],
  created_at: ISODate(),
  updated_at: ISODate()
}

// 3. products
{
  product_id: "prod_001",
  name: "iPhone 15 Pro Max",
  description: "Điện thoại cao cấp...",
  price: 29990000,
  category: "Điện thoại",
  stock: 50,
  images: [],
  specifications: {
    "Màn hình": "6.7 inch",
    "Chip": "A17 Pro",
    "RAM": "8GB"
  },
  metadata: {},
  created_at: ISODate(),
  updated_at: ISODate()
}

// 4. knowledge_base
{
  user_id: "system" | "user_001",
  category: "policy" | "general" | "shipping",
  knowledge: "Chính sách bảo hành 12 tháng...",
  metadata: {},
  created_at: ISODate()
}
```

**Các operations chính:**

```python
# User operations
create_user(user)
get_user(user_id)
update_user(user)

# Chat history operations
get_chat_history(user_id)
save_chat_history(chat_history)
add_message_to_history(user_id, message)
get_recent_messages(user_id, limit=10)  # ⭐ Key: Lấy 10 tin gần nhất

# Product operations
create_product(product)
get_product(product_id)
search_products(query, category, min_price, max_price, limit)
get_products_by_category(category, limit)

# Knowledge base operations
save_user_knowledge(user_id, knowledge, metadata)
get_user_knowledge(user_id, limit)
save_system_knowledge(knowledge, category, metadata)
get_system_knowledge(category, limit)
```

### 3. **Memory Service** (`services/memory_service.py`)

**Trách nhiệm:**
- Quản lý memory và context cho AI
- Lấy và format chat history
- Quản lý knowledge base (system + user)
- Build full context cho mỗi request

**Flow của Memory Service:**

```
User Request
    │
    ▼
┌──────────────────────────────────────────────┐
│ get_formatted_messages(user_id, limit=10)   │
│   ├─ MongoDB: get_recent_messages(10)       │
│   └─ Format: [{role: "user", content: ""}, │
│                {role: "assistant", ...}]     │
└──────────────────────────────────────────────┘
    │
    ▼
┌──────────────────────────────────────────────┐
│ get_system_context()                         │
│   ├─ MongoDB: get_system_knowledge()        │
│   └─ Format: "System Knowledge Base:\n      │
│               - Policy 1\n                   │
│               - Policy 2"                    │
└──────────────────────────────────────────────┘
    │
    ▼
┌──────────────────────────────────────────────┐
│ get_user_context(user_id)                   │
│   ├─ MongoDB: get_user_knowledge(user_id)  │
│   └─ Format: "User's previous info:\n       │
│               - Preference 1\n              │
│               - History 1"                   │
└──────────────────────────────────────────────┘
    │
    ▼
┌──────────────────────────────────────────────┐
│ build_full_context(user_id)                 │
│   └─ Combine all above into one string      │
└──────────────────────────────────────────────┘
```

**Key Methods:**

```python
# Chat context
get_conversation_context(user_id, message_limit=10)
  # Returns: String của 10 messages gần nhất
  # Format: "User: message\nAssistant: response\n..."

get_formatted_messages(user_id, message_limit=10)
  # Returns: List[dict] cho Semantic Kernel
  # Format: [{"role": "user", "content": "..."}, ...]

# Knowledge base
get_user_context(user_id)
  # Returns: String của user knowledge

get_system_context(category=None)
  # Returns: String của system knowledge

build_full_context(user_id, message_limit=10, ...)
  # Returns: Complete context string
  # = System knowledge + User knowledge + Chat history
```

### 4. **Plugin System**

#### 4.1 Weather Plugin (`plugins/weather_plugin.py`)

**Chức năng:**
- Lấy thông tin thời tiết từ OpenWeatherMap API
- Fallback to mock data nếu không có API key

**Semantic Kernel Integration:**

```python
@kernel_function(
    name="get_current_weather",
    description="Lấy thông tin thời tiết hiện tại của một địa điểm"
)
def get_current_weather(
    self,
    location: Annotated[str, "Tên thành phố"]
) -> Annotated[str, "Thông tin thời tiết"]:
    # 1. Check if API key exists
    # 2. If YES: Call OpenWeatherMap API
    #    GET api.openweathermap.org/data/2.5/weather
    #    Params: q=location, appid=key, units=metric, lang=vi
    # 3. If NO: Return mock data
    # 4. Format and return result
```

**Flow khi được gọi:**

```
Gemini decides to call function
    │
    ▼
extract parameters: {location: "Hanoi"}
    │
    ▼
WeatherPlugin.get_current_weather("Hanoi")
    │
    ├─► Check WEATHER_API_KEY
    │   │
    │   ├─ If exists:
    │   │   └─► HTTP GET to OpenWeatherMap
    │   │       └─► Parse JSON response
    │   │           └─► Format data
    │   │
    │   └─ If not exists:
    │       └─► Return mock data
    │
    ▼
Return formatted string to Gemini
```

#### 4.2 Product Plugin (`plugins/product_plugin.py`)

**Chức năng:**
- Truy vấn sản phẩm từ MongoDB
- Search, filter, get details

**Functions available:**

```python
@kernel_function(name="get_product_by_id", ...)
def get_product_by_id(product_id: str) -> str:
    # Query MongoDB: products.find_one({product_id})
    # Format and return product details

@kernel_function(name="search_products", ...)
def search_products(query: str) -> str:
    # Query MongoDB: products.find({
    #   $or: [
    #     {name: {$regex: query, $options: "i"}},
    #     {description: {$regex: query, $options: "i"}}
    #   ]
    # }).limit(5)
    # Format and return list

@kernel_function(name="get_products_by_category", ...)
def get_products_by_category(category: str) -> str:
    # Query MongoDB: products.find({category}).limit(10)
    # Format and return list

@kernel_function(name="search_products_by_price_range", ...)
def search_products_by_price_range(min_price: float, max_price: float) -> str:
    # Query MongoDB: products.find({
    #   price: {$gte: min_price, $lte: max_price}
    # }).limit(10)
    # Format and return list
```

**Flow example - Search products:**

```
User: "Tìm điện thoại dưới 30 triệu"
    │
    ▼
Gemini analyzes intent
    │
    ├─ Intent: Search products
    ├─ Category: Điện thoại
    └─ Price: < 30,000,000
    │
    ▼
Gemini calls: search_products_by_price_range(0, 30000000)
    │
    ▼
ProductPlugin.search_products_by_price_range(0, 30000000)
    │
    ├─► MongoDB query: db.products.find({
    │       price: {$gte: 0, $lte: 30000000}
    │   }).limit(10)
    │
    ├─► Results: [iPhone 15 Pro Max, Samsung S24 Ultra]
    │
    └─► Format:
        "Sản phẩm trong khoảng giá 0 - 30,000,000 VNĐ:
         1. iPhone 15 Pro Max - 29,990,000 VNĐ
            ID: prod_001 | Danh mục: Điện thoại | Tồn kho: 50
         2. Samsung Galaxy S24 Ultra - 27,990,000 VNĐ
            ID: prod_002 | Danh mục: Điện thoại | Tồn kho: 30"
    │
    ▼
Return to Gemini
    │
    ▼
Gemini generates natural response:
"Dưới đây là các điện thoại có giá dưới 30 triệu đồng:
 - iPhone 15 Pro Max: 29.99 triệu đồng, còn 50 máy
 - Samsung Galaxy S24 Ultra: 27.99 triệu đồng, còn 30 máy
 Bạn quan tâm sản phẩm nào ạ?"
```

---

## 🔄 Luồng xử lý tin nhắn chi tiết

### Case Study: "Thời tiết Hà Nội hôm nay thế nào?"

```
┌─────────────────────────────────────────────────────────────────┐
│ STEP 1: User Input Processing                                   │
└─────────────────────────────────────────────────────────────────┘

User Input: "Thời tiết Hà Nội hôm nay thế nào?"
User ID: "user_001"
Username: "Nguyen Van A"

main.py → chatbot.chat(user_id="user_001", 
                        user_message="Thời tiết Hà Nội...",
                        username="Nguyen Van A")

┌─────────────────────────────────────────────────────────────────┐
│ STEP 2: User & Message Persistence                              │
└─────────────────────────────────────────────────────────────────┘

chatbot.get_or_create_user("user_001", "Nguyen Van A")
    │
    └─► MongoDB: users.find_one({user_id: "user_001"})
        ├─ If exists: return User object
        └─ If not: 
            └─► users.insert_one({
                  user_id: "user_001",
                  username: "Nguyen Van A",
                  created_at: now,
                  updated_at: now
                })

memory_service.save_user_message("user_001", "Thời tiết Hà Nội...")
    │
    └─► MongoDB: chat_histories.update(
          {user_id: "user_001"},
          {$push: {messages: {
            role: "user",
            content: "Thời tiết Hà Nội hôm nay thế nào?",
            timestamp: now
          }}},
          {upsert: true}
        )

┌─────────────────────────────────────────────────────────────────┐
│ STEP 3: Memory & Context Retrieval                              │
└─────────────────────────────────────────────────────────────────┘

memory_service.get_formatted_messages("user_001", limit=10)
    │
    └─► MongoDB: chat_histories.find_one({user_id: "user_001"})
        └─► Get last 10 messages from messages array
        └─► Returns:
            [
              {role: "user", content: "Có laptop nào tốt?"},
              {role: "assistant", content: "MacBook Pro M3..."},
              {role: "user", content: "Giá bao nhiêu?"},
              {role: "assistant", content: "89.990.000 VNĐ"},
              ...
              {role: "user", content: "Thời tiết Hà Nội..."}  ← Current
            ]

_build_system_context("user_001")
    │
    ├─► memory_service.get_system_context()
    │   └─► MongoDB: knowledge_base.find({user_id: "system"})
    │       Returns: [
    │         "Chính sách bảo hành: 12 tháng cho điện thoại",
    │         "Miễn phí giao hàng toàn quốc cho đơn trên 5 triệu",
    │         "Hỗ trợ trả góp 0%"
    │       ]
    │
    └─► memory_service.get_user_context("user_001")
        └─► MongoDB: knowledge_base.find({user_id: "user_001"})
            Returns: [
              "Khách hàng quan tâm đến iPhone và MacBook",
              "Đã mua iPhone 14 Pro vào tháng trước"
            ]

Result: Complete context string:
"""
Bạn là một trợ lý AI thông minh và hữu ích.
Bạn có thể:
- Trả lời câu hỏi về sản phẩm
- Cung cấp thông tin thời tiết
- Tư vấn và hỗ trợ khách hàng

Hãy trả lời một cách tự nhiên, thân thiện và chính xác.

System Knowledge Base:
- Chính sách bảo hành: 12 tháng cho điện thoại
- Miễn phí giao hàng toàn quốc cho đơn trên 5 triệu
- Hỗ trợ trả góp 0%

User's previous information:
- Khách hàng quan tâm đến iPhone và MacBook
- Đã mua iPhone 14 Pro vào tháng trước
"""

┌─────────────────────────────────────────────────────────────────┐
│ STEP 4: Build Semantic Kernel Chat History                      │
└─────────────────────────────────────────────────────────────────┘

chat_history = SKChatHistory()

# Add system message
chat_history.add_system_message(system_context)

# Add previous messages (9 messages, exclude current)
for msg in recent_messages[:-1]:
    if msg["role"] == "user":
        chat_history.add_user_message(msg["content"])
    elif msg["role"] == "assistant":
        chat_history.add_assistant_message(msg["content"])

# Add current user message
chat_history.add_user_message("Thời tiết Hà Nội hôm nay thế nào?")

Result - Chat History structure:
[
  {role: "system", content: "Bạn là trợ lý AI...\nSystem Knowledge..."},
  {role: "user", content: "Có laptop nào tốt?"},
  {role: "assistant", content: "MacBook Pro M3..."},
  {role: "user", content: "Giá bao nhiêu?"},
  {role: "assistant", content: "89.990.000 VNĐ"},
  ...
  {role: "user", content: "Thời tiết Hà Nội hôm nay thế nào?"}
]

┌─────────────────────────────────────────────────────────────────┐
│ STEP 5: Gemini AI Processing with Function Calling              │
└─────────────────────────────────────────────────────────────────┘

execution_settings = {
  max_tokens: 2048,
  temperature: 0.7,
  function_choice_behavior: FunctionChoiceBehavior.Auto()
}

# Available functions registered with kernel:
available_functions = {
  "weather.get_current_weather": {
    description: "Lấy thông tin thời tiết hiện tại của một địa điểm",
    parameters: {location: str}
  },
  "weather.get_weather_forecast": {...},
  "product.get_product_by_id": {...},
  "product.search_products": {...},
  "product.get_products_by_category": {...},
  "product.search_products_by_price_range": {...}
}

chat_service.get_chat_message_content(
  chat_history=chat_history,
  settings=execution_settings,
  kernel=kernel
)

Gemini Analysis:
"""
User asks: "Thời tiết Hà Nội hôm nay thế nào?"
Intent: Get weather information
Location: Hà Nội (Hanoi)
Action: Need to call function to get weather data
"""

Gemini Decision: FUNCTION_CALL
{
  function: "weather.get_current_weather",
  arguments: {
    location: "Hanoi"
  }
}

┌─────────────────────────────────────────────────────────────────┐
│ STEP 6: Plugin Execution (Weather Plugin)                       │
└─────────────────────────────────────────────────────────────────┘

Semantic Kernel intercepts function call
    │
    └─► kernel.invoke_function("weather", "get_current_weather", 
                                 {"location": "Hanoi"})

WeatherPlugin.get_current_weather("Hanoi")
    │
    ├─► Check if self.api_key exists
    │   │
    │   ├─ If API key exists:
    │   │   │
    │   │   └─► HTTP Request:
    │   │       GET https://api.openweathermap.org/data/2.5/weather
    │   │       ?q=Hanoi
    │   │       &appid={WEATHER_API_KEY}
    │   │       &units=metric
    │   │       &lang=vi
    │   │       │
    │   │       └─► Response:
    │   │           {
    │   │             "main": {
    │   │               "temp": 28,
    │   │               "feels_like": 30,
    │   │               "humidity": 65
    │   │             },
    │   │             "weather": [
    │   │               {"description": "trời nắng, có mây"}
    │   │             ],
    │   │             "wind": {"speed": 3.5}
    │   │           }
    │   │
    │   └─ If no API key:
    │       └─► Return mock data
    │
    └─► Format result:
        """
        Thời tiết tại Hanoi:
        - Nhiệt độ: 28°C (cảm giác như 30°C)
        - Mô tả: trời nắng, có mây
        - Độ ẩm: 65%
        - Tốc độ gió: 3.5 m/s
        """

Function result returned to Gemini

┌─────────────────────────────────────────────────────────────────┐
│ STEP 7: Gemini Final Response Generation                        │
└─────────────────────────────────────────────────────────────────┘

Gemini receives function result:
{
  function: "weather.get_current_weather",
  result: "Thời tiết tại Hanoi:\n- Nhiệt độ: 28°C..."
}

Gemini generates natural language response:
"""
Hôm nay thời tiết Hà Nội khá đẹp! ☀️

Nhiệt độ khoảng 28°C, cảm giác như 30°C. Trời nắng có mây, 
độ ẩm 65% và gió nhẹ khoảng 3.5 m/s. Thời tiết thích hợp để 
đi dạo hoặc tham gia các hoạt động ngoài trời đấy! 

Bạn có kế hoạch ra ngoài không? 😊
"""

response = ChatMessageContent(
  role: "assistant",
  content: "Hôm nay thời tiết Hà Nội khá đẹp!..."
)

┌─────────────────────────────────────────────────────────────────┐
│ STEP 8: Save Assistant Response                                 │
└─────────────────────────────────────────────────────────────────┘

assistant_message = str(response)

memory_service.save_assistant_message("user_001", assistant_message)
    │
    └─► MongoDB: chat_histories.update(
          {user_id: "user_001"},
          {$push: {messages: {
            role: "assistant",
            content: "Hôm nay thời tiết Hà Nội khá đẹp!...",
            timestamp: now
          }}}
        )

┌─────────────────────────────────────────────────────────────────┐
│ STEP 9: Return to User                                          │
└─────────────────────────────────────────────────────────────────┘

return assistant_message

Display to console:
"""
Bot: Hôm nay thời tiết Hà Nội khá đẹp! ☀️

Nhiệt độ khoảng 28°C, cảm giác như 30°C. Trời nắng có mây, 
độ ẩm 65% và gió nhẹ khoảng 3.5 m/s. Thời tiết thích hợp để 
đi dạo hoặc tham gia các hoạt động ngoài trời đấy! 

Bạn có kế hoạch ra ngoài không? 😊
"""
```

---

## 🧠 Memory System Deep Dive

### Why 10 messages?

```python
CHAT_HISTORY_LIMIT = 10  # Config setting
```

**Lý do:**
1. **Token Limit**: Gemini có giới hạn token input. 10 messages cân bằng giữa context và token usage
2. **Relevant Context**: 10 messages gần nhất thường chứa đủ context cho conversation
3. **Performance**: Ít messages = faster processing, less DB load
4. **Cost**: Fewer tokens = lower API costs

### Memory Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      MEMORY LAYERS                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Layer 1: SHORT-TERM MEMORY (Chat History - 10 messages)       │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ - Lưu trong MongoDB: chat_histories collection         │    │
│  │ - Updated every message                                 │    │
│  │ - Loaded on every request (last 10)                    │    │
│  │ - Purpose: Maintain conversation flow                  │    │
│  └────────────────────────────────────────────────────────┘    │
│                                                                  │
│  Layer 2: LONG-TERM MEMORY (Knowledge Base)                    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ A. System Knowledge (Global)                           │    │
│  │    - Policies, shipping, payment info                  │    │
│  │    - Applied to ALL users                              │    │
│  │    - Rarely changes                                     │    │
│  │                                                         │    │
│  │ B. User Knowledge (Per-user)                           │    │
│  │    - User preferences                                   │    │
│  │    - Purchase history insights                         │    │
│  │    - Learned behaviors                                  │    │
│  │    - Applied only to specific user                     │    │
│  └────────────────────────────────────────────────────────┘    │
│                                                                  │
│  Layer 3: WORKING MEMORY (Current Request)                     │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ - Current message                                       │    │
│  │ - Plugin execution results                             │    │
│  │ - Temporary variables                                   │    │
│  └────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

### Memory Update Flow

```
New Message Arrives
    │
    ├─► Update SHORT-TERM (always)
    │   └─► chat_histories.messages.push(new_message)
    │
    ├─► Update USER KNOWLEDGE (conditionally)
    │   │   Triggers:
    │   │   - User shares preference: "Tôi thích iPhone"
    │   │   - User makes purchase
    │   │   - Important behavior pattern detected
    │   │
    │   └─► knowledge_base.insert({
    │         user_id: "user_001",
    │         knowledge: "User prefers iPhone",
    │         created_at: now
    │       })
    │
    └─► SYSTEM KNOWLEDGE (manual/admin only)
        └─► knowledge_base.insert({
              user_id: "system",
              category: "policy",
              knowledge: "New shipping policy...",
              created_at: now
            })
```

---

## 🔌 Plugin System Deep Dive

### How Semantic Kernel Function Calling Works

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. REGISTRATION PHASE (Application Startup)                     │
└─────────────────────────────────────────────────────────────────┘

kernel = Kernel()

# Register plugin
weather_plugin = WeatherPlugin(api_key="xxx")
kernel.add_plugin(weather_plugin, plugin_name="weather")

# Semantic Kernel extracts function metadata:
{
  "weather.get_current_weather": {
    "name": "get_current_weather",
    "description": "Lấy thông tin thời tiết hiện tại của một địa điểm",
    "parameters": {
      "location": {
        "type": "string",
        "description": "Tên thành phố hoặc địa điểm cần lấy thời tiết"
      }
    },
    "returns": {
      "type": "string",
      "description": "Thông tin thời tiết"
    }
  }
}

┌─────────────────────────────────────────────────────────────────┐
│ 2. RUNTIME PHASE (During Chat)                                  │
└─────────────────────────────────────────────────────────────────┘

# Gemini receives function definitions in prompt
Prompt to Gemini includes:
"""
You have access to these functions:
- weather.get_current_weather(location: str) -> str
  Description: Lấy thông tin thời tiết hiện tại của một địa điểm
  
- product.search_products(query: str) -> str
  Description: Tìm kiếm sản phẩm theo từ khóa
  
...

User: "Thời tiết Hà Nội?"
"""

# Gemini decides to use function
Response from Gemini:
{
  "function_call": {
    "name": "weather.get_current_weather",
    "arguments": {"location": "Hanoi"}
  }
}

# Semantic Kernel executes function
kernel.invoke_function(
  plugin_name="weather",
  function_name="get_current_weather",
  arguments={"location": "Hanoi"}
)
  │
  └─► WeatherPlugin.get_current_weather("Hanoi")
      └─► Returns: "Thời tiết tại Hanoi: 28°C..."

# Result sent back to Gemini
Gemini receives:
{
  "function_result": "Thời tiết tại Hanoi: 28°C..."
}

# Gemini generates final response
"Hôm nay thời tiết Hà Nội khá đẹp! Nhiệt độ 28°C..."
```

---

## 📊 Sequence Diagrams

### Complete Chat Flow

```
User    Main     Memory    MongoDB    Kernel    Gemini    Plugin
 │       │         │          │         │         │         │
 │──msg──▶         │          │         │         │         │
 │       │         │          │         │         │         │
 │       │──save───▶─────────▶         │         │         │
 │       │         │   insert msg      │         │         │
 │       │         │          │         │         │         │
 │       │──get────▶─────────▶         │         │         │
 │       │         │   get 10 msgs     │         │         │
 │       │◀────────│◀─────────          │         │         │
 │       │         │          │         │         │         │
 │       │──get kb─▶─────────▶         │         │         │
 │       │         │  get knowledge    │         │         │
 │       │◀────────│◀─────────          │         │         │
 │       │         │          │         │         │         │
 │       │─────────────────────chat────▶         │         │
 │       │         │          │         │         │         │
 │       │         │          │         │──prompt─▶        │
 │       │         │          │         │         │         │
 │       │         │          │         │◀─fn call         │
 │       │         │          │         │         │         │
 │       │         │          │         │──invoke─────────▶│
 │       │         │          │         │         │         │
 │       │         │          │         │         │    [execute]
 │       │         │          │         │         │         │
 │       │         │          │         │◀─────────result──│
 │       │         │          │         │         │         │
 │       │         │          │         │──result─▶        │
 │       │         │          │         │         │         │
 │       │         │          │         │         │ [generate]
 │       │         │          │         │         │         │
 │       │         │          │         │◀────response─────│
 │       │         │          │         │         │         │
 │       │◀────────────────────response─         │         │
 │       │         │          │         │         │         │
 │       │──save───▶─────────▶         │         │         │
 │       │         │  insert response  │         │         │
 │       │         │          │         │         │         │
 │◀─resp─│         │          │         │         │         │
```

---

## 🎯 Key Takeaways

1. **10 Messages Limit**: Cân bằng giữa context quality và performance
2. **Memory Layers**: Short-term (chat), Long-term (knowledge), Working (current)
3. **MongoDB as Central Store**: All persistent data stored here
4. **Semantic Kernel as Orchestrator**: Manages AI, plugins, function calling
5. **Gemini as Brain**: Makes decisions, generates responses
6. **Plugins as Tools**: Extend AI capabilities (weather, products, etc.)
7. **Memory Service as Context Builder**: Aggregates all relevant information
8. **Async Architecture**: Non-blocking operations for better performance

---

## 🔮 Extension Points

Để mở rộng hệ thống, bạn có thể:

1. **Add More Plugins**: Email, calendar, database queries, API calls
2. **Enhance Memory**: Add RAG (Retrieval Augmented Generation)
3. **Better Knowledge Management**: Semantic search, vector embeddings
4. **Multi-user Support**: Improve isolation and personalization
5. **Analytics**: Track usage, popular queries, performance metrics
6. **Caching**: Redis for frequently accessed data
7. **Event System**: Webhook notifications, async processing
