# Semantic Memory Migration Guide

## 🎯 Tổng quan

Dự án đã được nâng cấp từ **MongoDB-based knowledge base** sang **Semantic Memory** của Semantic Kernel với:
- ✅ **Vector embeddings** (Google Text Embedding)
- ✅ **Semantic search** (tìm kiếm thông minh dựa trên ngữ nghĩa)
- ✅ **ChromaDB** vector store (lưu trữ embeddings)

## 📊 Kiến trúc mới

```
┌─────────────────────────────────────────────────────────┐
│                   MEMORY SYSTEM                         │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌────────────────┐          ┌─────────────────────┐    │
│  │  Chat History  │          │  Knowledge Base     │    │
│  │   (MongoDB)    │          │ (Semantic Memory)   │    │
│  │                │          │                     │    │
│  │ - user msgs    │          │ - System knowledge  │   │
│  │ - assistant    │          │ - User knowledge    │   │
│  │   msgs         │          │                     │   │
│  │ - 10 recent    │          │ Vector Embeddings:  │   │
│  │   messages     │          │ ┌─────────────────┐ │   │
│  └────────────────┘          │ │   ChromaDB      │ │   │
│         │                    │ │   + Google      │ │   │
│         │                    │ │   Text Embed    │ │   │
│         │                    │ └─────────────────┘ │   │
│         │                    └─────────────────────┘   │
│         │                              │                │
│         └──────────────┬───────────────┘                │
│                        ▼                                 │
│              ┌──────────────────┐                       │
│              │  Memory Service  │                       │
│              │   (Orchestrator) │                       │
│              └──────────────────┘                       │
└─────────────────────────────────────────────────────────┘
```

## 🔄 So sánh trước và sau

### Trước (MongoDB Only)

```python
# Lấy knowledge - NO semantic search
knowledge = db.get_system_knowledge(category="policy", limit=10)
# Returns: Tất cả knowledge trong category "policy"
# Problem: Không biết cái nào relevant với câu hỏi hiện tại
```

### Sau (Semantic Memory)

```python
# Lấy knowledge - WITH semantic search
knowledge = await semantic_memory.get_relevant_system_knowledge(
    query="bảo hành điện thoại bao lâu",  # User's actual question
    category="policy",
    limit=5,
    relevance_score=0.7  # Only get relevant ones
)
# Returns: Chỉ những knowledge LIÊN QUAN đến "bảo hành điện thoại"
# ✅ Thông minh hơn, chính xác hơn!
```

## 🚀 Cách hoạt động

### 1. **Lưu Knowledge (với Embeddings)**

```python
# System knowledge
await semantic_memory.save_system_knowledge(
    knowledge="Chính sách bảo hành 12 tháng cho điện thoại",
    category="policy"
)

# Process:
# 1. Text → Google Text Embedding API
# 2. Tạo vector embedding (768 dimensions)
# 3. Lưu vào ChromaDB với metadata
# 4. Index để search nhanh
```

### 2. **Tìm kiếm Semantic**

```python
# User asks: "bảo hành máy bao lâu?"
results = await semantic_memory.get_relevant_system_knowledge(
    query="bảo hành máy bao lâu",
    limit=3
)

# Process:
# 1. Query → Embedding (vector)
# 2. Vector similarity search trong ChromaDB
#    - Cosine similarity
#    - Find top K most similar vectors
# 3. Return corresponding text
# 4. Filter by relevance score

# Result: 
# - "Chính sách bảo hành 12 tháng..." ← HIGH similarity
# - "Đổi trả trong 7 ngày..." ← MEDIUM similarity
# - Không trả về shipping info ← LOW similarity
```

### 3. **Context Building**

```python
# Old way (MongoDB)
system_ctx = memory_service.get_system_context()
# → Lấy ALL system knowledge (không liên quan)

# New way (Semantic Memory)
system_ctx = await memory_service.get_system_context(
    current_message="bảo hành máy bao lâu"
)
# → Chỉ lấy knowledge LIÊN QUAN đến bảo hành
# → Tiết kiệm tokens, context chính xác hơn!
```

## 📦 Components

### 1. **SemanticMemoryService** (`services/semantic_memory_service.py`)

**Chức năng:**
- Quản lý Semantic Memory
- Tích hợp ChromaDB + Google Embeddings
- Semantic search

**Key methods:**
```python
# Save
await save_system_knowledge(knowledge, category)
await save_user_knowledge(user_id, knowledge, category)

# Search
await get_relevant_system_knowledge(query, limit, relevance_score)
await get_relevant_user_knowledge(user_id, query, limit)

# Build context
await build_system_context(current_message)
await build_user_context(user_id, current_message)
```

### 2. **MemoryService** (`services/memory_service.py`)

**Updated:**
- Giữ nguyên MongoDB cho chat history
- Chuyển knowledge base sang Semantic Memory
- Methods giờ là `async`

```python
# Chat history - MongoDB (không đổi)
save_user_message(user_id, content)
save_assistant_message(user_id, content)
get_formatted_messages(user_id, limit=10)

# Knowledge base - Semantic Memory (MỚI)
await get_system_context(current_message="...")
await get_user_context(user_id, current_message="...")
await save_system_knowledge(knowledge, category)
await save_user_knowledge(user_id, knowledge)
```

### 3. **Main Application** (`main.py`)

**Updated:**
```python
# Initialize Semantic Memory
self.semantic_memory_service = SemanticMemoryService(
    google_api_key=config.GOOGLE_API_KEY,
    collection_name=config.MEMORY_COLLECTION,
    embedding_model=config.EMBEDDING_MODEL
)

# Initialize Memory Service (hybrid)
self.memory_service = MemoryService(
    mongodb_service=self.db_service,
    semantic_memory_service=self.semantic_memory_service
)

# Get context with semantic search
system_knowledge = await self.memory_service.get_system_context(
    current_message=user_message  # ← KEY: pass current message
)
```

## 🔧 Cài đặt

### 1. **Install dependencies**

```bash
pip install -r requirements.txt
```

New packages:
- `chromadb>=0.4.0` - Vector database
- `numpy>=1.24.0` - For vector operations

### 2. **Configuration**

File `.env`:
```env
# Existing...
GOOGLE_API_KEY=your_key_here

# New for Semantic Memory
EMBEDDING_MODEL=models/embedding-001
MEMORY_COLLECTION=semantic_memory
MEMORY_RELEVANCE_SCORE=0.7
```

### 3. **Seed Semantic Memory**

```bash
python utils/seed_semantic_memory.py
```

Output:
```
============================================================
SEEDING SEMANTIC MEMORY
============================================================
✓ Saved: policy - system_policy_1234567890.123
✓ Saved: shipping - system_shipping_1234567890.456
...
✓ Saved: user_001 - preference - user_user_001_1234567890.789
...
✓ Semantic Memory seeding completed successfully!

🔍 Testing semantic search...
Found 3 relevant items for 'chính sách bảo hành':
  1. Chính sách bảo hành: 12 tháng cho điện thoại...
  2. Đổi trả sản phẩm trong vòng 7 ngày...
  3. Có chương trình thu cũ đổi mới...
```

## 💡 Ví dụ thực tế

### Case 1: User hỏi về bảo hành

```
User: "Máy bị lỗi có được đổi không?"

Flow:
1. Current message: "Máy bị lỗi có được đổi không?"

2. Semantic search in system knowledge:
   Query embedding: [0.234, -0.567, 0.123, ...]
   
3. Find similar vectors:
   - "Chính sách bảo hành 12 tháng..." (score: 0.89) ✅
   - "Đổi trả trong 7 ngày nếu lỗi..." (score: 0.95) ✅✅
   - "Miễn phí giao hàng..." (score: 0.23) ❌
   
4. Return top 2 (score >= 0.7):
   - Đổi trả trong 7 ngày...
   - Chính sách bảo hành 12 tháng...

5. AI receives ONLY relevant context
   → Answer: "Được ạ! Nếu máy bị lỗi trong 7 ngày..."
```

### Case 2: User hỏi về giá

```
User: "iPhone 15 Pro Max giá bao nhiêu?"

Flow:
1. Current message: "iPhone 15 Pro Max giá bao nhiêu?"

2. Semantic search:
   - System knowledge: NO relevant (giá không ở trong knowledge base)
   - User knowledge for user_001:
     * "Đã mua iPhone 15 Pro Max..." (score: 0.88) ✅
     * "Thích sản phẩm Apple..." (score: 0.76) ✅
   
3. AI receives:
   - User knowledge (biết user đã mua iPhone 15)
   - Can use product plugin to get price
   
4. AI response: "Bạn đã mua iPhone 15 Pro Max rồi đúng không? 
   Hiện tại giá là 29,990,000 VNĐ..."
```

## 🎯 Lợi ích

| Feature | Before (MongoDB) | After (Semantic Memory) |
|---------|------------------|------------------------|
| **Search** | Filter by category | Semantic similarity |
| **Relevance** | Get all in category | Only relevant items |
| **Context** | Generic | Message-specific |
| **Intelligence** | Keyword matching | Understanding meaning |
| **Token usage** | High (all knowledge) | Low (only relevant) |
| **Accuracy** | Medium | High |

## 📊 Vector Embeddings

```
Text: "Chính sách bảo hành 12 tháng cho điện thoại"
         ↓ (Google Text Embedding API)
Vector: [0.234, -0.567, 0.123, ..., 0.456]  (768 dimensions)
         ↓ (Store in ChromaDB)
Indexed and ready for similarity search!

Query: "bảo hành máy bao lâu"
         ↓
Vector: [0.245, -0.554, 0.118, ..., 0.443]
         ↓ (Cosine similarity)
Similarity: 0.92 (Very similar!) → Return this knowledge
```

## 🔮 Future Enhancements

1. **RAG (Retrieval Augmented Generation)**
   - Embed toàn bộ product catalog
   - Semantic search products by description

2. **Multi-modal Embeddings**
   - Product images + descriptions
   - Better product recommendations

3. **Conversation Memory**
   - Embed conversation history
   - Better context from past chats

4. **Advanced Filtering**
   - Hybrid search (semantic + metadata filters)
   - Time-based relevance

## 🐛 Troubleshooting

### ChromaDB không khởi tạo được
```bash
# Delete old db
rm -rf ./chroma_db

# Re-run seed
python utils/seed_semantic_memory.py
```

### Google Embedding API errors
```bash
# Check API key
echo $GOOGLE_API_KEY

# Check quota
# Visit: https://console.cloud.google.com/
```

### No results from semantic search
```bash
# Check relevance score (lower it)
MEMORY_RELEVANCE_SCORE=0.5  # in .env

# Check if data is seeded
python utils/seed_semantic_memory.py
```

## 📚 References

- [Semantic Kernel Memory](https://learn.microsoft.com/en-us/semantic-kernel/memories/)
- [ChromaDB Documentation](https://docs.trychroma.com/)
- [Google Text Embedding](https://ai.google.dev/api/embeddings)
