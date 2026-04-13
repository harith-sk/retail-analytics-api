from typing import Optional, Dict
from app.models.schemas import UserInDB
from app.core.security import get_password_hash
from app.core.config import settings

class UserStore:
    """
    In-memory user storage (for demo purposes)
    
    In production, this would be a database
    """
    
    def __init__(self):
        # Initialize with default admin user
        self._users: Dict[str, UserInDB] = {
            settings.DEFAULT_USERNAME: UserInDB(
                username=settings.DEFAULT_USERNAME,
                hashed_password=get_password_hash(settings.DEFAULT_PASSWORD),
                is_active=True
            )
        }
    
    def get_user(self, username: str) -> Optional[UserInDB]:
        """Get user by username"""
        return self._users.get(username)
    
    def create_user(self, username: str, password: str) -> UserInDB:
        """
        Create a new user
        
        Args:
            username: User's username
            password: Plain text password (will be hashed)
        
        Returns:
            Created user object
        """
        user = UserInDB(
            username=username,
            hashed_password=get_password_hash(password),
            is_active=True
        )
        self._users[username] = user
        return user

# Global user store instance
user_store = UserStore()