import time
import random
import pandas as pd
from app.core.data_store import DataStore
import logging
import heapq

# Suppress logging interference
logging.getLogger("app.core").setLevel(logging.WARNING)

def generate_mock_data(size=100000):
    print(f"Generatng mock dataset of {size} products...")
    data = []
    categories = ["Electronics", "Furniture", "Clothing", "Toys", "Food"]
    for i in range(size):
        data.append({
            "sku": f"SKU_{i:07d}",
            "name": f"Product {i}",
            "category": random.choice(categories),
            "price": random.uniform(5.0, 2000.0),
            "cost": random.uniform(1.0, 1000.0)
        })
    return pd.DataFrame(data)

def run_benchmark():
    store = DataStore()
    df = generate_mock_data(500000) # Half a million rows
    
    print("\n--- Starting Benchmarks ---")
    
    # 1. Loading speed
    start_time = time.time()
    store.load_products(df)
    load_time = time.time() - start_time
    print(f"Load 500,000 Products Time: {load_time:.4f} seconds")
    
    # 2. Extract Top 10 using Heap algorithm (Our Implementation)
    start_time = time.time()
    top_10 = store.get_top_products(10, metric="price")
    heap_time = time.time() - start_time
    print(f"Extract Top 10 (Heap O(N log K)): {heap_time:.4f} seconds")
    
    # 3. Extract Top 10 using traditional sorting (Alternative baseline)
    products_list = list(store._products.values())
    start_time = time.time()
    sorted_products = sorted(products_list, key=lambda x: x.get("price", 0), reverse=True)[:10]
    sort_time = time.time() - start_time
    print(f"Extract Top 10 (Full Sort O(N log N)): {sort_time:.4f} seconds")
    
    print(f"\nPerformance Improvement: Heap is {sort_time / heap_time if heap_time > 0 else float('inf'):.2f}x faster than standard sorting")

if __name__ == "__main__":
    run_benchmark()
