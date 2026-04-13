# Engineering & Architecture Decisions

This project takes production-industry standards and compresses them into a performant scale.

## 1. Why FastAPI? (Over Flask / Django)
FastAPI operates using Python's modern `async/await` methodology (specifically utilizing `Starlette` bindings under the hood). This dramatically increases concurrent network capabilities vs synchronous frameworks like standard Flask implementations.
Additionally, it provides Pydantic data validation and auto-generates swagger documentation at `/docs`, completely removing the friction of manual endpoint reporting.

## 2. Global State In-Memory DataStore (Over SQL Databases)
While standard CRUD projects utilize Postgres/MySQL, this specific algorithm-heavy Hackathon project leverages raw memory tracking. 
**Why?** SQL `ORDER BY` operations inherently lack specialized algorithm access for Graph traversal logic without massive latency. By storing our matrix datasets in purely relational dictionaries locally (`app/core/data_store.py`), our math happens without TCP network overhead boundaries, enabling sub-millisecond computations. We protect these variables specifically using `threading.Lock`.

## 3. JWT Handshaking
We explicitly chose Stateless **JWT Bearer Token** authentication using `python-jose` vs Stateful session tracking (Redis). By storing authorization credentials on the client JWT itself, our FastAPI architecture mathematically decodes access instantly (in `app/core/security.py`). The routes remain uncoupled and performant.

## 4. Middleware & Observability 
We employ custom `BaseHTTPMiddleware` attached to context-variable injection (`contextvars`) to decouple logger arguments. 
- **The Issue:** Native logging creates an impenetrable wall of console output impossible to connect per-user. 
- **The Solution:** By injecting a UUID specific `correlation_id` to each HTTP handshake as it enters our door, the subsequent structured JSON log dumps are directly parsable by ELK/Datadog dashboards precisely mapping individual client lifecycle.
