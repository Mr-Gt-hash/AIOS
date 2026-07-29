import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
from datetime import timedelta
import pytest
from fastapi import HTTPException
from app.core.security import create_access_token, verify_access_token, RoleChecker, UserTokenData


def test_jwt_token_creation_and_verification():
    user_data = {"sub": "usr-123", "username": "testuser", "roles": ["admin", "ceo"]}
    token = create_access_token(user_data, expires_delta=timedelta(minutes=15))
    
    verified_data = verify_access_token(token)
    assert verified_data.user_id == "usr-123"
    assert verified_data.username == "testuser"
    assert "admin" in verified_data.roles


def test_rbac_role_checker_success():
    role_checker = RoleChecker(allowed_roles=["admin", "ceo"])
    user = UserTokenData(user_id="usr-1", username="admin_user", roles=["admin"])
    result = role_checker(user)
    assert result.user_id == "usr-1"


def test_rbac_role_checker_unauthorized():
    role_checker = RoleChecker(allowed_roles=["admin"])
    user = UserTokenData(user_id="usr-2", username="dev_user", roles=["employee"])
    with pytest.raises(HTTPException) as exc_info:
        role_checker(user)
    assert exc_info.value.status_code == 403
