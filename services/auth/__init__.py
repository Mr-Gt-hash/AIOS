"""
AIOS Authentication Package (v2.0)
Exposes the auth service.
"""
from services.auth.auth_service import auth_service, AuthService, User, Session, APIKey

__all__ = ["auth_service", "AuthService", "User", "Session", "APIKey"]
