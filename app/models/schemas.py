from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import date


class ProductSchema(BaseModel):
    """Product catalog item"""
    sku: str = Field(..., min_length=1, max_length=50, description="Product SKU/ID")
    name: str = Field(..., min_length=1, max_length=200)
    category: str
    parent_category: Optional[str] = None  # NEW: For category hierarchy
    price: float = Field(..., gt=0, description="Price must be positive")
    cost: Optional[float] = Field(None, ge=0)
    
    @validator('sku')
    def sku_must_be_uppercase(cls, v):
        """Ensure SKU is uppercase for consistency"""
        return v.upper()

class SalesSchema(BaseModel):
    """Sales transaction record"""
    transaction_id: str
    date: date
    sku: str
    quantity: int = Field(..., gt=0)
    revenue: float = Field(..., gt=0)
    customer_id: Optional[str] = None
    
    @validator('date', pre=True)
    def parse_date(cls, v):
        """Handle multiple date formats"""
        if isinstance(v, str):
            from datetime import datetime
            # Try common formats
            for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%d-%m-%Y']:
                try:
                    return datetime.strptime(v, fmt).date()
                except ValueError:
                    continue
            raise ValueError(f'Date format not recognized: {v}')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "transaction_id": "TXN001",
                "date": "2024-02-26",
                "sku": "ELEC001",
                "quantity": 2,
                "revenue": 1999.98,
                "customer_id": "CUST123"
            }
        }

class InventorySchema(BaseModel):
    """Inventory snapshot"""
    sku: str
    current_stock: int = Field(..., ge=0)
    reorder_point: Optional[int] = Field(None, ge=0)
    last_updated: date

class UploadResponse(BaseModel):
    """Response for upload endpoints"""
    success: bool
    records_processed: int
    records_dropped: int = 0
    message: str
    errors: Optional[list] = None



class Token(BaseModel):
    """Response model for login endpoint"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Token expiration time in seconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 1800
            }
        }

class LoginRequest(BaseModel):
    """Request model for login"""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    
    class Config:
        json_schema_extra = {
            "example": {
                "username": "admin",
                "password": "hackathon2024"
            }
        }

class User(BaseModel):
    """User model (what's returned after authentication)"""
    username: str
    is_active: bool = True
    
    class Config:
        json_schema_extra = {
            "example": {
                "username": "admin",
                "is_active": True
            }
        }

class UserInDB(User):
    """User model with hashed password (stored in DB/memory)"""
    hashed_password: str