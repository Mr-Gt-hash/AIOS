import pytest
import sys
import os

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.auth.auth_service import auth_service, User


def test_auth_user_registration_and_authentication():
    # Cleanup DB test file if exists
    test_db = "auth_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)
        
    from services.auth.auth_service import AuthService
    service = AuthService(db_path=test_db)
    
    # Register
    user = service.register_user("sprint_admin", "password123", ["admin", "ceo"])
    assert user.username == "sprint_admin"
    assert "admin" in user.roles
    
    # Try duplicate registration
    with pytest.raises(ValueError, match="already taken"):
        service.register_user("sprint_admin", "password123", ["employee"])
        
    # Authenticate success
    auth_user = service.authenticate_user("sprint_admin", "password123")
    assert auth_user is not None
    assert auth_user.user_id == user.user_id
    
    # Authenticate fail
    bad_user = service.authenticate_user("sprint_admin", "wrong_password")
    assert bad_user is None
    
    # Cleanup
    if os.path.exists(test_db):
        os.remove(test_db)


def test_jwt_token_flow():
    test_db = "auth_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)
        
    from services.auth.auth_service import AuthService
    service = AuthService(db_path=test_db)
    
    user = service.register_user("user_token", "pass", ["employee"])
    token = service.create_access_token(user)
    assert token != ""
    
    claims = service.verify_token(token)
    assert claims["sub"] == user.user_id
    assert claims["username"] == "user_token"
    
    # Verify active session tracking
    sessions = service.list_active_sessions()
    assert len(sessions) == 1
    assert sessions[0].username == "user_token"
    
    if os.path.exists(test_db):
        os.remove(test_db)


def test_api_key_provisioning():
    test_db = "auth_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)
        
    from services.auth.auth_service import AuthService
    service = AuthService(db_path=test_db)
    
    raw_key = service.generate_api_key("owner-123", "n8n trigger key")
    assert raw_key.startswith("aios_")
    
    apikey_rec = service.validate_api_key(raw_key)
    assert apikey_rec is not None
    assert apikey_rec.owner_id == "owner-123"
    assert apikey_rec.description == "n8n trigger key"
    
    bad_key = service.validate_api_key("invalid_key")
    assert bad_key is None
    
    if os.path.exists(test_db):
        os.remove(test_db)
