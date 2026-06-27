"""
Input validation and sanitization
"""

import re
from typing import Optional


def sanitize_query(query: str, max_length: int = 2000) -> str:
    """Sanitize user query"""
    query = query.strip()
    if len(query) > max_length:
        raise ValueError(f"Query exceeds maximum length of {max_length}")
    if len(query) < 1:
        raise ValueError("Query cannot be empty")
    
    # Remove potentially harmful characters
    query = re.sub(r'[^\w\s\?\.\,\:\-\;]', '', query)
    return query


def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_username(username: str) -> bool:
    """Validate username format"""
    if len(username) < 3 or len(username) > 100:
        return False
    pattern = r'^[a-zA-Z0-9_-]+$'
    return re.match(pattern, username) is not None


def validate_password(password: str) -> tuple[bool, Optional[str]]:
    """
    Validate password strength.
    Returns (is_valid, error_message)
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain uppercase letter"
    
    if not re.search(r'[0-9]', password):
        return False, "Password must contain digit"
    
    if not re.search(r'[!@#$%^&*()_+=-]', password):
        return False, "Password must contain special character"
    
    return True, None
