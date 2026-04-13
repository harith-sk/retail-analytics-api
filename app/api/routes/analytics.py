from fastapi import APIRouter, HTTPException, Query, Depends, Request
from app.core.data_store import data_store
from typing import Optional
from datetime import date, datetime
from app.api.dependencies import get_current_user  # NEW IMPORT
from app.models.schemas import User  # NEW IMPORT


router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/top-products")
def get_top_products(
    request: Request,
    limit: int = Query(10, ge=1, le=100, description="Number of products to return"),
    metric: str = Query("price", description="Ranking metric: price, cost"),
    current_user: User = Depends(get_current_user) 
):
    """
    Get top K products by specified metric
    
    Uses heap algorithm for O(n log k) performance
    """
    valid_metrics = ["price", "cost"]
    if metric not in valid_metrics:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid metric. Must be one of: {', '.join(valid_metrics)}"
        )
    
    # Get products from data store (using heap algorithm!)
    top_products = data_store.get_top_products(limit=limit, metric=metric)
    
    if not top_products:
        return {
            "limit": limit,
            "metric": metric,
            "products": [],
            "message": "No products loaded. Please upload product CSV first."
        }
    
    return {
        "limit": limit,
        "metric": metric,
        "count": len(top_products),
        "products": top_products
    }

@router.get("/revenue-by-category")
def get_revenue_by_category(
    request: Request,
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)", regex=r'^\d{4}-\d{2}-\d{2}$'),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)", regex=r'^\d{4}-\d{2}-\d{2}$'),
    current_user: User = Depends(get_current_user) 
):
    """
    Get total revenue grouped by product category
    
    Optionally filter by date range
    """
    # Validate date format if provided
    if start_date or end_date:
        if not (start_date and end_date):
            raise HTTPException(
                status_code=400,
                detail="Both start_date and end_date must be provided together"
            )
        
        # Validate date format
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            if start > end:
                raise HTTPException(
                    status_code=400,
                    detail="start_date must be before or equal to end_date"
                )
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid date format. Use YYYY-MM-DD (e.g., 2024-02-26)"
            )
    
    revenue = data_store.get_revenue_by_category(start_date, end_date)
    
    if not revenue:
        return {
            "start_date": start_date,
            "end_date": end_date,
            "categories": {},
            "message": "No sales data available for the specified date range."
        }
    
    # Sort by revenue descending
    sorted_revenue = dict(sorted(revenue.items(), key=lambda x: x[1], reverse=True))
    
    return {
        "start_date": start_date,
        "end_date": end_date,
        "total_revenue": sum(revenue.values()),
        "categories": sorted_revenue
    }


@router.get("/stock-alerts")
def get_stock_alerts(
    request: Request,
    threshold: Optional[int] = Query(None, ge=0, description="Stock level threshold"),
    current_user: User = Depends(get_current_user) 
):
    """
    Get products with stock below threshold
    
    If threshold not provided, uses each product's reorder_point
    """
    alerts = data_store.get_stock_alerts(threshold)
    
    return {
        "threshold": threshold,
        "alert_count": len(alerts),
        "products": alerts
    }

@router.get("/stats")
def get_data_stats(
    request: Request,
    current_user: User = Depends(get_current_user) 
):
    """Get data store statistics"""
    
    return data_store.get_stats()


@router.get("/sales-trends")
def get_sales_trends(
    request: Request,
    sku: Optional[str] = Query(None, description="Product SKU to analyze"),
    period: str = Query("daily", description="Period: daily, weekly, monthly"),
    window_size: int = Query(7, ge=2, le=30, description="Moving average window size"),
    current_user: User = Depends(get_current_user)
):
    """
    Get sales trends with moving average
    
    🔒 Requires authentication
    
    Uses SLIDING WINDOW algorithm for O(n) moving average calculation
    
    Example:
        GET /analytics/sales-trends?sku=ELEC001&period=daily&window_size=7
        
    Returns daily sales with 7-day moving average
    """
    valid_periods = ["daily", "weekly", "monthly"]
    if period not in valid_periods:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid period. Must be one of: {', '.join(valid_periods)}"
        )
    
    trends = data_store.get_sales_trends(sku=sku, period=period, window_size=window_size)
    
    if not trends.get("dates"):
        return {
            "message": "No sales data available",
            "sku": sku,
            "period": period
        }
    
    return trends

@router.get("/related-products/{sku}")
def get_related_products(
    sku: str,
    request: Request,
    max_products: int = Query(5, ge=1, le=20, description="Max related products"),
    max_depth: int = Query(2, ge=1, le=3, description="Relationship depth"),
    current_user: User = Depends(get_current_user)
):
    """
    Find related products using BFS graph traversal
    
    🔒 Requires authentication
    
    Uses BFS (Breadth-First Search) to explore co-purchase network
    
    Example:
        GET /analytics/related-products/ELEC001?max_products=5&max_depth=2
        
    Returns products frequently bought together:
    - Depth 1: Direct co-purchases
    - Depth 2: Co-purchases of co-purchases
    
    Algorithm: BFS traverses graph level-by-level, finding "customers who bought X also bought Y"
    """
    result = data_store.get_related_products(
        sku=sku,
        max_products=max_products,
        max_depth=max_depth
    )
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result



@router.get("/categories/tree")
def get_category_tree(request: Request, current_user: User = Depends(get_current_user)):
    """
    Get complete category hierarchy tree
    
    🔒 Requires authentication
    
    Uses DFS (Depth-First Search) to build nested category structure
    
    Algorithm: DFS explores tree depth-first, visiting each branch completely
    before moving to the next branch
    
    Example response:
    {
        "tree": {
            "name": "Root",
            "children": [
                {
                    "name": "Electronics",
                    "children": [
                        {"name": "Smartphones", "product_count": 2},
                        {"name": "Laptops", "product_count": 1}
                    ]
                }
            ]
        }
    }
    """
    return data_store.get_category_tree()

@router.get("/categories/{category}/subcategories")
def get_subcategories(
    category: str,
    request: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Get all subcategories of a category using DFS
    
    🔒 Requires authentication
    
    Uses DFS to recursively find all descendant categories
    
    Example:
        GET /analytics/categories/Electronics/subcategories
        
    Returns: ["Smartphones", "Laptops", "Tablets", ...]
    """
    result = data_store.get_all_subcategories(category)
    
    if not result["subcategories"]:
        return {
            "category": category,
            "subcategories": [],
            "message": f"No subcategories found for '{category}'"
        }
    
    return result