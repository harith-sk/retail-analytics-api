import pytest
import pandas as pd
from datetime import datetime
import threading
from app.core.data_store import DataStore

@pytest.fixture
def empty_store():
# Reset global singleton to avoid test interference
    store = DataStore()
    return store

@pytest.fixture
def sample_products():
    return pd.DataFrame([
        {"sku": "SKU001", "name": "Laptop", "category": "Electronics", "price": 1000},
        {"sku": "SKU002", "name": "Mouse", "category": "Electronics", "price": 50},
        {"sku": "SKU003", "name": "Desk", "category": "Furniture", "price": 300},
        {"sku": "SKU004", "name": "Chair", "category": "Furniture", "price": 150},
        {"sku": "SKU005", "name": "Lamp", "category": "Furniture", "price": 30},
    ])

def test_load_products(empty_store, sample_products):
    count = empty_store.load_products(sample_products)
    assert count == 5
    assert empty_store.get_product("SKU001")["price"] == 1000
    assert empty_store.get_product("SKU_NONE") is None

def test_get_top_products_heap(empty_store, sample_products):
    empty_store.load_products(sample_products)
    
    # Get top 2 by price
    top = empty_store.get_top_products(limit=2, metric="price")
    assert len(top) == 2
    assert top[0]["sku"] == "SKU001"  # 1000
    assert top[1]["sku"] == "SKU003"  # 300

def test_thread_safety(empty_store, sample_products):
    empty_store.load_products(sample_products)
    
    exceptions = []
    
    def worker():
        try:
            # spam reads and writes to test Lock
            for _ in range(100):
                empty_store.get_product("SKU001")
                empty_store.load_inventory(pd.DataFrame([{"sku": "SKU001", "current_stock": 10}]))
                empty_store.get_all_products()
        except Exception as e:
            exceptions.append(e)

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
        
    assert len(exceptions) == 0, "Race condition detected, exception raised during concurrent access"
