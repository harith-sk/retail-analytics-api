from fastapi import APIRouter, UploadFile, File, HTTPException, Request
from app.models.schemas import UploadResponse
from app.core.data_store import data_store
import pandas as pd
from io import StringIO

router = APIRouter(prefix="/upload", tags=["Data Upload"])

@router.post("/products", response_model=UploadResponse)
async def upload_products(request: Request, file: UploadFile = File(...)):
    """
    Upload product catalog CSV
    
    Required columns: sku, name, category, price
    Optional columns: cost
    """
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    try:
        # Read CSV content
        contents = await file.read()
        csv_string = contents.decode('utf-8')
        
        # Parse CSV
        df = pd.read_csv(StringIO(csv_string))
        
        # Validate required columns
        required_cols = ['sku', 'name', 'category', 'price']
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        if missing_cols:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required columns: {', '.join(missing_cols)}"
            )
        
        # EDGE CASE HANDLING: Drop duplicates, invalid types, and missing data safely
        initial_len = len(df)
        df = df.drop_duplicates(subset=['sku'])
        df['price'] = pd.to_numeric(df['price'], errors='coerce')
        df = df.dropna(subset=['sku', 'name', 'price'])
        records_dropped = initial_len - len(df)
        
        # Check for empty DataFrame after purge
        if df.empty:
            raise HTTPException(status_code=400, detail="CSV file is empty or all rows were malformed")
        
        # Load into data store
        count = data_store.load_products(df)
        
        return UploadResponse(
            success=True,
            records_processed=count,
            records_dropped=records_dropped,
            message=f"Successfully loaded {count} products (Dropped {records_dropped} invalid rows)"
        )
    
    except pd.errors.EmptyDataError:
        raise HTTPException(status_code=400, detail="CSV file is empty or malformed")
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@router.post("/sales", response_model=UploadResponse)
async def upload_sales(request: Request, file: UploadFile = File(...)):
    """
    Upload sales transactions CSV
    
    Required columns: transaction_id, date, sku, quantity, revenue
    Optional columns: customer_id
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    try:
        contents = await file.read()
        csv_string = contents.decode('utf-8')
        df = pd.read_csv(StringIO(csv_string))
        
        required_cols = ['transaction_id', 'date', 'sku', 'quantity', 'revenue']
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        if missing_cols:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required columns: {', '.join(missing_cols)}"
            )
        
        # EDGE CASE HANDLING: Scrub sales data
        initial_len = len(df)
        df = df.drop_duplicates(subset=['transaction_id'])
        df['quantity'] = pd.to_numeric(df['quantity'], errors='coerce')
        df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce')
        df = df.dropna(subset=['transaction_id', 'sku', 'quantity', 'revenue', 'date'])
        records_dropped = initial_len - len(df)
        
        if df.empty:
            raise HTTPException(status_code=400, detail="CSV file is empty or all rows were malformed")
        
        # Convert date column to datetime
        df['date'] = pd.to_datetime(df['date'], errors='coerce').dt.date
        df = df.dropna(subset=['date']) # Just in case date parsing failed
        
        count = data_store.load_sales(df)
        
        return UploadResponse(
            success=True,
            records_processed=count,
            records_dropped=records_dropped,
            message=f"Successfully loaded {count} sales records (Dropped {records_dropped} invalid rows)"
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@router.post("/inventory", response_model=UploadResponse)
async def upload_inventory(request: Request, file: UploadFile = File(...)):
    """
    Upload inventory snapshot CSV
    
    Required columns: sku, current_stock
    Optional columns: reorder_point, last_updated
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    try:
        contents = await file.read()
        csv_string = contents.decode('utf-8')
        df = pd.read_csv(StringIO(csv_string))
        
        required_cols = ['sku', 'current_stock']
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        if missing_cols:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required columns: {', '.join(missing_cols)}"
            )
            
        initial_len = len(df)
        df = df.drop_duplicates(subset=['sku'])
        df['current_stock'] = pd.to_numeric(df['current_stock'], errors='coerce')
        df = df.dropna(subset=['sku', 'current_stock'])
        records_dropped = initial_len - len(df)
        
        if df.empty:
            raise HTTPException(status_code=400, detail="CSV file is empty or all rows were malformed")
        
        count = data_store.load_inventory(df)
        
        return UploadResponse(
            success=True,
            records_processed=count,
            records_dropped=records_dropped,
            message=f"Successfully loaded {count} inventory records (Dropped {records_dropped} invalid rows)"
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")