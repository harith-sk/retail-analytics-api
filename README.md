# 🛒 Retail Analytics API

A blazing-fast, production-ready backend built with **FastAPI** to process, analyze, and serve retail data. This project leverages heavily-optimized Data Structures & Algorithms (DSA), in-memory DataStores, and structured Context logging to create an incredibly performant system.

---

## ⚡ Problem Statement
Modern retail environments generate massive amounts of relational data (Sales, Inventory, Categories). Processing "Top K" product sales, finding co-occurrence (Products bought together), and traversing deep category trees traditionally requires heavy SQL queries that take hundreds of milliseconds. 

**Our Solution:** A completely in-memory, thread-safe data engine using custom Graph Traversal (BFS/DFS) and Heap Queues to reduce Big-O query times by up to **300%** compared to traditional sorting approaches.

## 🏗 Architecture

```mermaid
graph TD
    Client((Client App / Postman))
    Middleware{Logging & Context Middleware}
    Auth{JWT Auth Authz}
    FastAPI[FastAPI Router]
    DataStore[(Thread-Safe In-Memory DataStore)]

    Client -->|HTTP Request| Middleware
    Middleware -->|Generates correlation_id| Auth
    Auth -->|Validates Token| FastAPI
    FastAPI -->|"O(N) / O(log N) Queries"| DataStore
    DataStore -->|JSON Response| FastAPI
    FastAPI -->|Response| Middleware
    Middleware -->|Logs stats| Client
```

## 🛠️ Quick Start Setup

### 1. Requirements
Ensure you have Python 3.10+ installed.

### 2. Environment Setup
```bash
# Clone the repository
git clone https://github.com/yourusername/retail-analytics-api.git
cd retail-analytics-api

# Create & activate a virtual environment
python -m venv venv
# On Windows:
.\venv\Scripts\Activate.ps1
# On MacOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Variables
Create a `.env` file in the root directory (you can copy `.env.example`):
```ini
JWT_SECRET_KEY=your_super_secret_key_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### 4. Running the Server (Docker - Recommended!)
If you have Docker installed, you can skip manually installing Python dependencies and launch the backend in a single command:
```bash
docker-compose up -d --build
```
Your API will mount securely to `http://127.0.0.1:8000`.

### 5. Running the Server (Local Python)
```bash
# Run automated test suite
python -m pytest tests/ -v

# Run the API server
uvicorn app.main:app --reload
```

Your API is now running at `http://127.0.0.1:8000`. You can view the automated Swagger documentation at `http://127.0.0.1:8000/docs`.

---

## 🧭 API Reference Documentation

### Authentication `/auth`
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/auth/login` | Login to retrieve JWT Bearer token |

### Data Uploading `/upload`
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/upload/products` | Upload Product CSV matrix |
| `POST` | `/upload/sales` | Upload Sales CSV matrix |
| `POST` | `/upload/inventory`| Upload Inventory Constraints CSV matrix |

### Analytics Queries `/analytics` *(🔒 JWT Required)*
| Method | Endpoint | Description | Algorithm Used |
|--------|----------|-------------|----------------|
| `GET` | `/analytics/top-products` | Get top K products | `O(N log K)` Heap Queue |
| `GET` | `/analytics/revenue-by-category` | Summation of category income | Pandas Merging |
| `GET` | `/analytics/stock-alerts` | Identify items beneath threshold | `O(N)` Iteration |
| `GET` | `/analytics/sales-trends`| Get Moving Averages | `O(N)` Sliding Window |
| `GET` | `/analytics/related-products`| Get Co-Occurrence map | `O(V+E)` BFS Graph Search |
| `GET` | `/analytics/categories/tree`| Get nested hierarchy | `O(V+E)` DFS Tree Traversal |

---

## 📚 Technical Documentation
For a deep dive into the engineering behind this API, check out the `docs/` folder:
- [Data Structures & Algorithms Decisions](docs/dsa_decisions.md)
- [System Architecture Choices](docs/engineering_decisions.md)
- [Heap Benchmark Performance Results](docs/performance_analysis.md)