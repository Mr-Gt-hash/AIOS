from datetime import datetime, timedelta, timezone
from typing import Optional, List
from jose import jwt, JWTError
from pydantic import BaseModel
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings

security_bearer = HTTPBearer(auto_error=False)


class UserTokenData(BaseModel):
    user_id: str
    username: str
    roles: List[str] = ["employee"]


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def verify_access_token(token: str) -> UserTokenData:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("sub", "")
        username: str = payload.get("username", "")
        roles: List[str] = payload.get("roles", ["employee"])

        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token claims: missing subject identifier.",
            )
        return UserTokenData(user_id=user_id, username=username, roles=roles)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials or token expired.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user(auth: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer)) -> UserTokenData:
    if not auth or not auth.credentials:
        # Fallback for dev mode if debug is enabled
        if settings.DEBUG:
            return UserTokenData(user_id="dev-admin-id", username="dev_admin", roles=["admin", "ceo"])
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required.",
        )
    return verify_access_token(auth.credentials)


class RoleChecker:
    """Dependency for Role-Based Access Control (RBAC)."""

    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, user: UserTokenData = Depends(get_current_user)) -> UserTokenData:
        has_role = any(role in user.roles for role in self.allowed_roles)
        if not has_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Allowed roles: {self.allowed_roles}",
            )
        return user
