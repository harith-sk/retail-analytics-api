from fastapi import APIRouter, HTTPException, status, Depends, Request
from datetime import timedelta
from app.models.schemas import Token, LoginRequest, User
from app.core.security import verify_password, create_access_token
from app.core.users import user_store
from app.core.config import settings
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=Token)
def login(request: Request, credentials: LoginRequest):
    """
    Login endpoint - returns JWT token
    
    Steps:
    1. Verify username exists
    2. Verify password matches
    3. Create JWT token
    4. Return token
    
    Example:
        POST /auth/login
        Body: {"username": "admin", "password": "hackathon2024"}
        
        Response: {
            "access_token": "eyJhbGci...",
            "token_type": "bearer",
            "expires_in": 1800
        }
    """
    # Get user from store
    user = user_store.get_user(credentials.username)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify password
    if not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, 
        expires_delta=access_token_expires
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # Convert to seconds
    )

@router.get("/me", response_model=User)
def get_current_user_info(request: Request, current_user: User = Depends(get_current_user)):
    """
    Get current user info
    
    Requires valid JWT token in Authorization header
    
    Example:
        GET /auth/me
        Headers: {"Authorization": "Bearer eyJhbGci..."}
        
        Response: {
            "username": "admin",
            "is_active": true
        }
    """
    return current_user