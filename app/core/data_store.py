from collections import defaultdict, deque
from threading import Lock
from typing import Dict, Any, List, Optional
import pandas as pd
import heapq
from datetime import datetime

class DataStore:
    """
    Thread-safe in-memory data storage for retail analytics
    
    Uses threading.Lock to prevent race conditions when:
    - Uploading CSV while queries are running
    - Multiple concurrent queries
    """
    
    def __init__(self):
        # Data storage
        self._products: Dict[str, Dict] = {}
        self._sales: pd.DataFrame = pd.DataFrame()
        self._inventory: Dict[str, Dict] = {}
        
        # Thread safety
        self._lock = Lock()
        
        # Metadata
        self._last_updated = {
            'products': None,
            'sales': None,
            'inventory': None
        }
    
    # ==================== PRODUCT OPERATIONS ====================
    
    def load_products(self, df: pd.DataFrame) -> int:
        """Load products from DataFrame"""
        new_products = {}
        for _, row in df.iterrows():
            sku = str(row['sku']).upper()
            new_products[sku] = {
                'sku': sku,
                'name': row['name'],
                'category': row['category'],
                'parent_category': row.get('parent_category', 'Root'),  # NEW
                'price': float(row['price']),
                'cost': float(row.get('cost', 0))
                }
    
        with self._lock:
            self._products = new_products
            self._last_updated['products'] = datetime.now()
    
        return len(new_products)
    
    def get_product(self, sku: str) -> Optional[Dict]:
        """Get single product by SKU - thread-safe"""
        with self._lock:
            product = self._products.get(sku.upper())
            return product.copy() if product else None
    
    def get_all_products(self) -> List[Dict]:
        """Get all products - returns copy to prevent external modification"""
        with self._lock:
            return list(self._products.values())
    
    def get_top_products(self, limit: int = 10, metric: str = "revenue") -> List[Dict]:
        """
        Get top K products using heap algorithm
        
        Time complexity: O(n log k) - much faster than sorting O(n log n)
        when k << n (e.g., top 10 from 100,000 products)
        """
        with self._lock:
            products_list = list(self._products.values())
        
        if not products_list:
            return []
        
        # Use heap for efficient top-K (your Day 1 learning!)
        return heapq.nlargest(
            limit, 
            products_list, 
            key=lambda x: x.get(metric, 0)
        )
    
    # ==================== SALES OPERATIONS ====================
    
    def load_sales(self, df: pd.DataFrame) -> int:
        """Load sales data from DataFrame"""
        sales_df = df.copy()
        if 'sku' in sales_df.columns:
            sales_df['sku'] = sales_df['sku'].astype(str).str.upper()
        if 'date' in sales_df.columns:
            sales_df['date'] = pd.to_datetime(sales_df['date']).dt.date

        with self._lock:
            self._sales = sales_df
            self._last_updated['sales'] = datetime.now()
        
        return len(sales_df)
    
    def get_sales_by_date_range(self, start_date: str, end_date: str) -> pd.DataFrame:
        """Get sales within date range"""
        with self._lock:
            if self._sales.empty:
                return pd.DataFrame()
            
            mask = (
                (self._sales['date'] >= start_date) & 
                (self._sales['date'] <= end_date)
            )
            return self._sales[mask].copy()
    
    
    def get_revenue_by_category(self, start_date: Optional[str] = None, 
                                end_date: Optional[str] = None) -> Dict[str, float]:
        """
        Calculate total revenue by category
        
        Joins sales with products to get categories

        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        """
        with self._lock:
            if self._sales.empty or not self._products:
                return {}
            
            sales_df = self._sales.copy()
            products_df = pd.DataFrame(self._products.values())
        
        # Filter by date if provided
        if start_date and end_date:
            try:
                start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
                end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            except ValueError:
                return {}
            
            mask = (sales_df['date'] >= start_date_obj) & (sales_df['date'] <= end_date_obj)
            sales_df = sales_df[mask]
        
        # Handle empty results
        if sales_df.empty:
            return {}
        
        # Join sales with products to get category
        merged = sales_df.merge(products_df[['sku', 'category']], on='sku', how='left')
        merged['category'] = merged['category'].fillna('Unknown')
        
        # Group by category and sum revenue
        revenue_by_cat = merged.groupby('category')['revenue'].sum().to_dict()
        
        return revenue_by_cat
    
    # ==================== INVENTORY OPERATIONS ====================
    
    def load_inventory(self, df: pd.DataFrame) -> int:
        """Load inventory data"""
        new_inventory = {}
        for _, row in df.iterrows():
            sku = str(row['sku']).upper()
            new_inventory[sku] = {
                'sku': sku,
                'current_stock': int(row['current_stock']),
                'reorder_point': int(row.get('reorder_point', 10)),
                'last_updated': row.get('last_updated', datetime.now())
            }
        
        with self._lock:
            self._inventory = new_inventory
            self._last_updated['inventory'] = datetime.now()
        
        return len(new_inventory)
    
    def get_stock_alerts(self, threshold: Optional[int] = None) -> List[Dict]:
        """
        Get products with stock below threshold
        
        If threshold not provided, use reorder_point
        """
        with self._lock:
            inventory_list = list(self._inventory.values())
            products_dict = self._products.copy()
        
        alerts = []
        for item in inventory_list:
            check_level = threshold if threshold else item.get('reorder_point', 10)
            
            if item['current_stock'] < check_level:
                # Enrich with product details
                product = products_dict.get(item['sku'], {})
                alerts.append({
                    'sku': item['sku'],
                    'name': product.get('name', 'Unknown'),
                    'category': product.get('category', 'Unknown'),
                    'current_stock': item['current_stock'],
                    'reorder_point': item.get('reorder_point', 10)
                })
        
        return alerts
    
    # ==================== METADATA ====================
    
    def get_stats(self) -> Dict[str, Any]:
        """Get data store statistics"""
        with self._lock:
            return {
                'products_count': len(self._products),
                'sales_count': len(self._sales),
                'inventory_count': len(self._inventory),
                'last_updated': self._last_updated
            }

    def get_sales_trends(
        self, 
        sku: Optional[str] = None,
        period: str = "daily",
        window_size: int = 7
    ) -> Dict[str, Any]:
        """
        Calculate sales trends with moving average using sliding window algorithm
    
        Args:
            sku: Optional product SKU to filter by
            period: Aggregation period (daily, weekly, monthly)
            window_size: Window size for moving average
    
        Returns:
            Dictionary with dates, actual sales, and moving average
        
        Algorithm: Sliding Window - O(n) time complexity
        Instead of recalculating sum for each window (O(n×k)),
        we slide the window by adding new value and removing old value
        """
        with self._lock:
            if self._sales.empty:
                return {"dates": [], "sales": [], "moving_avg": []}
        
            sales_df = self._sales.copy()
    
        # Filter by SKU if provided
        if sku:
            sales_df = sales_df[sales_df['sku'] == sku.upper()]
            if sales_df.empty:
                return {"sku": sku, "dates": [], "sales": [], "moving_avg": []}
    
        # Group by date and sum revenue
        daily_sales = sales_df.groupby('date')['revenue'].sum().reset_index()
        daily_sales = daily_sales.sort_values('date')
    
        # Handle different periods
        if period == "weekly":
            daily_sales['week'] = pd.to_datetime(daily_sales['date']).dt.to_period('W')
            daily_sales = daily_sales.groupby('week')['revenue'].sum().reset_index()
            daily_sales['date'] = daily_sales['week'].astype(str)
            window_size = max(1, window_size // 7)  # Adjust window for weekly
        elif period == "monthly":
            daily_sales['month'] = pd.to_datetime(daily_sales['date']).dt.to_period('M')
            daily_sales = daily_sales.groupby('month')['revenue'].sum().reset_index()
            daily_sales['date'] = daily_sales['month'].astype(str)
            window_size = max(1, window_size // 30)  # Adjust window for monthly
    
        dates = daily_sales['date'].astype(str).tolist()
        sales = daily_sales['revenue'].tolist()
    
        # Calculate moving average using SLIDING WINDOW algorithm
        moving_avg = []
    
        if len(sales) < window_size:
            # Not enough data for window, just return averages of available data
            for i in range(len(sales)):
                avg = sum(sales[:i+1]) / (i + 1)
                moving_avg.append(round(avg, 2))
        else:
            # Sliding window algorithm
            # Step 1: Calculate first window
            window_sum = sum(sales[:window_size])
            moving_avg.append(round(window_sum / window_size, 2))
        
            # Step 2: Slide the window - O(n) instead of O(n×k)
            for i in range(window_size, len(sales)):
                # Add new element, remove old element
                window_sum = window_sum + sales[i] - sales[i - window_size]
                moving_avg.append(round(window_sum / window_size, 2))
        
            # Fill beginning with partial averages
            for i in range(window_size - 1):
                avg = sum(sales[:i+1]) / (i + 1)
                moving_avg.insert(i, round(avg, 2))
    
        return {
            "sku": sku if sku else "all_products",
            "period": period,
            "window_size": window_size,
            "dates": dates,
            "actual_sales": sales,
            "moving_average": moving_avg,
            "total_revenue": sum(sales),
            "data_points": len(sales)
        }


    def _build_copurchase_graph(self) -> Dict[str, Dict[str, int]]:
        """
        Build co-purchase graph from sales data
    
        Graph structure: {product_A: {product_B: count, product_C: count}}
        Meaning: product_A was bought with product_B 'count' times
    
        Algorithm: Build adjacency list representation of graph
        """
        with self._lock:
            if self._sales.empty:
                return {}
            sales_df = self._sales.copy()
    
        # Group sales by transaction to find products bought together
        transactions = sales_df.groupby('transaction_id')['sku'].apply(list).tolist()
    
        # Build graph: for each transaction, connect all products
        graph = defaultdict(lambda: defaultdict(int))
    
        for transaction in transactions:
            # Connect each product to every other product in the transaction
            for i, product_a in enumerate(transaction):
                for j, product_b in enumerate(transaction):
                    if i != j:  # Don't connect product to itself
                        graph[product_a.upper()][product_b.upper()] += 1
    
        return dict(graph)

    def get_related_products(
        self, 
        sku: str, 
        max_products: int = 5,
        max_depth: int = 2
    ) -> Dict[str, Any]:
        """
        Find related products using BFS (Breadth-First Search) graph traversal
    
        Args:
            sku: Product SKU to find related products for
            max_products: Maximum number of related products to return
            max_depth: Maximum relationship depth (1=direct, 2=friends of friends)
    
        Returns:
            List of related products with relationship strength
        
        Algorithm: BFS Graph Traversal - O(V + E) where V=products, E=connections
        Explores co-purchase graph level by level to find related products
        """
        sku = sku.upper()
    
        # Check if product exists
        with self._lock:
            if sku not in self._products:
                return {
                    "sku": sku,
                    "error": "Product not found",
                    "related_products": []
                }
    
        # Build co-purchase graph
        graph = self._build_copurchase_graph()
    
        if sku not in graph:
            return {
                "sku": sku,
                "message": "No co-purchase data available for this product",
                "related_products": []
            }
    
        # BFS Algorithm
        visited = {sku}  # Track visited nodes to avoid cycles
        queue = deque([(sku, 0)])  # Queue of (product, depth)
        related = []  # Results: (product, depth, strength)
    
        while queue and len(related) < max_products:
            current_sku, depth = queue.popleft()
        
            # Don't go deeper than max_depth
            if depth >= max_depth:
                continue
        
            # Explore neighbors (products bought together)
            if current_sku in graph:
                # Sort neighbors by co-purchase count (strongest relationships first)
                neighbors = sorted(
                    graph[current_sku].items(),
                    key=lambda x: x[1],
                    reverse=True
                )
            
                for neighbor_sku, copurchase_count in neighbors:
                    if neighbor_sku not in visited:
                        visited.add(neighbor_sku)
                    
                        # Get product details
                        product = self._products.get(neighbor_sku, {})
                    
                        related.append({
                            "sku": neighbor_sku,
                            "name": product.get("name", "Unknown"),
                            "category": product.get("category", "Unknown"),
                            "price": product.get("price", 0),
                            "relationship_strength": copurchase_count,
                            "relationship_depth": depth + 1
                        })
                    
                        # Add to queue for further exploration
                        queue.append((neighbor_sku, depth + 1))
                    
                        # Stop if we have enough results
                        if len(related) >= max_products:
                            break
    
        # Sort by relationship strength
        related.sort(key=lambda x: x['relationship_strength'], reverse=True)
    
        return {
            "sku": sku,
            "product_name": self._products.get(sku, {}).get("name", "Unknown"),
            "max_depth": max_depth,
            "related_products": related[:max_products],
            "algorithm": "BFS (Breadth-First Search)",
            "complexity": "O(V + E) where V=products, E=co-purchase connections"
        }

    def _build_category_tree(self) -> Dict[str, List[str]]:
        """
        Build category hierarchy tree
    
        Returns adjacency list: {parent_category: [child_categories]}
        """
        with self._lock:
            if not self._products:
                return {}
            products_list = list(self._products.values())
    
        tree = defaultdict(list)
        categories_seen = set()
    
        for product in products_list:
            category = product.get('category')
            parent = product.get('parent_category', 'Root')
        
            if category and category not in categories_seen:
                tree[parent].append(category)
                categories_seen.add(category)
    
        return dict(tree)

    def get_category_tree(self) -> Dict[str, Any]:
        """
        Get complete category hierarchy using DFS
    
        Algorithm: DFS (Depth-First Search) - O(V + E) where V=categories, E=parent-child links
        Explores tree depth-first to build nested structure
        """
        tree = self._build_category_tree()
    
        def dfs_build_tree(node: str, depth: int = 0) -> Dict[str, Any]:
            """
            Recursive DFS to build nested category structure
        
            DFS explores each branch completely before moving to next branch
            """
            children = tree.get(node, [])
        
            result = {
                "name": node,
                "depth": depth,
                "children": []
            }
        
            # Recursively build children (DFS goes deep first)
            for child in sorted(children):
                result["children"].append(dfs_build_tree(child, depth + 1))
        
            # Count products in this category
            with self._lock:
                products_in_category = [
                    p for p in self._products.values()
                    if p.get('category') == node or p.get('parent_category') == node
                ]
        
            result["product_count"] = len(products_in_category)
        
            return result
    
        # Start DFS from root
        category_tree = dfs_build_tree("Root")
    
        return {
            "tree": category_tree,
            "algorithm": "DFS (Depth-First Search)",
            "complexity": "O(V + E) where V=categories, E=parent-child relationships"
        }

    def get_all_subcategories(self, category: str) -> List[str]:
        """
        Get all subcategories using DFS traversal
    
        Example: "Electronics" returns ["Smartphones", "Laptops", ...]
    
        Algorithm: DFS recursively finds all descendants
        """
        tree = self._build_category_tree()
    
        def dfs_collect_subcategories(node: str) -> List[str]:
            """DFS to collect all descendant categories"""
            subcategories = []
        
            if node in tree:
                for child in tree[node]:
                    subcategories.append(child)
                    # Recurse to get children of children (DFS)
                    subcategories.extend(dfs_collect_subcategories(child))
        
            return subcategories
    
        subcategories = dfs_collect_subcategories(category)
    
        return {
            "category": category,
            "subcategories": subcategories,
            "count": len(subcategories),
            "algorithm": "DFS (Depth-First Search)"
        }

# Global singleton instance
data_store = DataStore()