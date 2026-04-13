from contextvars import ContextVar
from typing import Optional

# Context variables for request tracking
correlation_id_var: ContextVar[Optional[str]] = ContextVar("correlation_id", default=None)
user_id_var: ContextVar[Optional[str]] = ContextVar("user_id", default=None)


def get_correlation_id() -> Optional[str]:
    """Get current correlation ID"""
    return correlation_id_var.get()


def set_correlation_id(correlation_id: str) -> None:
    """Set correlation ID for current context"""
    correlation_id_var.set(correlation_id)


def get_user_id() -> Optional[str]:
    """Get current user ID"""
    return user_id_var.get()


def set_user_id(user_id: str) -> None:
    """Set user ID for current context"""
    user_id_var.set(user_id)