# Project Decisions Log

## 2024-02-26: Data Structure Decisions

### Top-K Products Algorithm
**Decision:** Use `heapq.nlargest()` instead of full sorting

**Benchmark Results:**
- Dataset: 100,000 products
- Sorting: 25.3ms
- Heap: 8.0ms  
- **Speedup: 3.17x faster**

**Why it matters:**
- Time complexity: O(n log k) vs O(n log n)
- When k=10 and n=100,000: ~5-6x fewer operations
- Scales better as dataset grows

**Implementation:**
```python
top_products = heapq.nlargest(k, products, key=lambda x: x['revenue'])
```

**Trade-off:** Only works when we need top K. If we need full ranking, sorting is better.

## 2024-02-26: API Framework Decision

### FastAPI vs Flask
**Decision:** FastAPI

**Reasons:**
1. Auto-generated Swagger docs at `/docs` - judges can test API instantly
2. Type hints catch errors early (good for learning)
3. Async support for concurrent requests
4. Modern Python best practices

**First endpoint built:** GET /analytics/top-products
- Mock data for now
- Proper error handling (400 for invalid inputs)
- Query parameters: limit (1-100), metric (revenue/quantity/profit)
## 2024-02-26: Learning Note - Type Hints

### Optional vs Default Values
**Question:** Why use `Optional[str]` vs `str = "default"`?

**Answer:**
- `str = "default"` - parameter is optional, always has a value (the default)
- `Optional[str] = None` - parameter is optional, might be None inside function

**Use Optional when:**
- You need to distinguish "not provided" from "provided with value"
- Example: `category=None` means "don't filter", not "filter by empty string"

**Current code:** No Optional needed because all parameters have non-None defaults.


# DSA Algorithms Showcase

## 1. Sliding Window - Sales Trends (O(n))

### Problem
Calculate 7-day moving average of daily sales

### Naive Approach (O(n×k))
```python
for each day:
    sum = 0
    for last 7 days:
        sum += sales[day]
    avg = sum / 7
# Recalculates sum every time!
```

### Optimized Approach (O(n))
```python
window_sum = sum(first 7 days)  # Calculate once
for each new day:
    window_sum = window_sum + new_day - old_day  # Reuse sum!
    avg = window_sum / 7
```

### Performance Gain
- 100 days, 7-day window
- Naive: 100 × 7 = 700 operations
- Sliding: 7 + 93 = 100 operations
- **7x faster!**

### Endpoint
`GET /analytics/sales-trends?window_size=7`

---

## 2. BFS - Related Products (O(V + E))

### Problem
Find products frequently bought together

### Data Structure
Co-purchase graph:
Product A --10--> Product B (bought together 10 times)
Product A --5---> Product C
Product B --8---> Product D

### Algorithm
BFS explores graph level by level:
1. Start at Product A
2. Level 1: Find B (10), C (5) - direct co-purchases
3. Level 2: Find D (8) - co-purchases of B

### Why BFS over DFS?
- BFS finds closest relationships first (better for recommendations)
- Level-by-level = "customers who bought X also bought Y"

### Endpoint
`GET /analytics/related-products/ELEC001?max_depth=2`

---

## 3. DFS - Category Hierarchy (O(V + E))

### Problem
Navigate nested category tree

### Data Structure
Tree:
Root
├── Electronics
│   ├── Smartphones
│   └── Laptops
└── Fashion

### Algorithm
DFS explores depth-first:
1. Start at Root
2. Go deep into Electronics
3. Visit Smartphones completely
4. Back to Electronics, then Laptops
5. Back to Root, then Fashion

### Why DFS over BFS?
- Natural for tree structures
- Builds nested JSON easily
- Explores each branch completely

### Endpoint
`GET /analytics/categories/tree`

🎯 Reflection Questions
Answer in docs/decisions.md:

Why use sliding window for moving average?

Answer: ____________________


Why BFS for related products instead of DFS?

Answer: ____________________


How would you handle a category tree with 1000 levels?

Answer: ____________________


What's the space complexity of your BFS implementation?

Answer: ____________________




🏆 You Now Have 6 DSA Algorithms!
DayAlgorithmUse CaseComplexity1Hash TableProduct lookupO(1)1HeapTop-K productsO(n log k)4Sliding WindowMoving averageO(n)4BFSRelated productsO(V+E)4DFSCategory treeO(V+E)FutureTwo PointersDate rangeO(log n)


markdown# Logging Architecture

## Overview
Production-grade structured logging with correlation IDs, performance monitoring, and error tracking.

## Features

### 1. Correlation IDs
Every request gets a unique UUID that tracks it through the system.

**Example:**
Request: abc-123-def
→ Login attempt | correlation_id: abc-123-def
→ Token generated | correlation_id: abc-123-def
→ Response sent | correlation_id: abc-123-def

**Benefit:** Can trace a single user's request through all log entries.

### 2. Structured Logging (JSON)
Logs are written in JSON format for easy parsing.

**Example:**
```json
{
  "timestamp": "2024-02-26T10:30:00Z",
  "level": "INFO",
  "message": "Login successful",
  "correlation_id": "abc-123",
  "user_id": "admin",
  "duration_ms": 45.2
}
```

**Benefit:** Easy to search, filter, aggregate in log management tools.

### 3. Multiple Log Levels
- DEBUG: Detailed info for debugging
- INFO: General informational messages
- WARNING: Warning messages (invalid input, slow requests)
- ERROR: Error messages with stack traces
- CRITICAL: Critical failures

### 4. Multiple Outputs
- **Console:** Colored, human-readable (development)
- **File (app_*.log):** JSON format, all logs (production)
- **File (errors_*.log):** JSON format, errors only (alerting)

### 5. Performance Monitoring
Automatically logs:
- Request duration for every endpoint
- Warns on slow requests (>1 second)

**Example:**
[WARNING] Slow request: /analytics/top-products took 1250ms

## Log Locations
logs/
├── app_20240226.log       # All logs (JSON)
├── errors_20240226.log    # Errors only (JSON)
└── [daily rotation]

## Querying Logs

### Find all requests by correlation ID
```bash
grep "abc-123-def" logs/app_20240226.log
```

### Find all errors
```bash
cat logs/errors_20240226.log
```

### Find slow requests
```bash
grep "Slow request" logs/app_20240226.log
```

### Find requests by user
```bash
grep '"user_id": "admin"' logs/app_20240226.log
```

## Production Considerations

In production, integrate with:
- **ELK Stack** (Elasticsearch, Logstash, Kibana)
- **Datadog** for real-time monitoring
- **CloudWatch** (AWS)
- **Stackdriver** (GCP)

All use JSON logs for easy ingestion.

🎯 Reflection Questions
Answer in docs/decisions.md:

Why use correlation IDs?

Answer: ____________________


Why log in JSON format instead of plain text?

Answer: ____________________


What's the difference between WARNING and ERROR?

Answer: ____________________


How would you find all requests made by user "admin"?

Answer: ____________________



