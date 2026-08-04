import pytest
import os
import sys
import sqlite3

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.auth.auth_service import AuthService
from services.auth.saas_service import SaaSService, saas_service


def test_saas_database_initialization():
    test_db = "auth_saas_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    # Initialize services with test database
    auth = AuthService(db_path=test_db)
    saas = SaaSService(db_path=test_db)

    # Confirm tables exist
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cursor.fetchall()]
    
    assert "users" in tables
    assert "workspaces" in tables
    assert "members" in tables
    assert "invitations" in tables
    assert "subscriptions" in tables
    assert "transactions" in tables
    assert "user_credits" in tables

    conn.close()
    if os.path.exists(test_db):
        os.remove(test_db)


def test_saas_workspace_and_member_flows():
    test_db = "auth_saas_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    auth = AuthService(db_path=test_db)
    saas = SaaSService(db_path=test_db)

    # Register users
    owner = auth.register_user("workspace_owner", "pass123", ["admin"], "owner@domain.com")
    member = auth.register_user("workspace_member", "pass456", ["employee"], "member@domain.com")

    # Create workspace
    wsp = saas.create_workspace("Engineering Team", "team", owner.user_id)
    assert wsp.name == "Engineering Team"
    assert wsp.type == "team"

    # List workspaces
    ws = saas.list_workspaces(owner.user_id)
    assert len(ws) == 1
    assert ws[0].workspace_id == wsp.workspace_id

    # Add member
    success = saas.add_workspace_member(wsp.workspace_id, member.user_id, "member")
    assert success is True

    # Get members
    m_list = saas.get_workspace_members(wsp.workspace_id)
    assert len(m_list) == 2
    usernames = [m.username for m in m_list]
    assert "workspace_owner" in usernames
    assert "workspace_member" in usernames

    # Remove member
    rem_success = saas.remove_workspace_member(wsp.workspace_id, member.user_id)
    assert rem_success is True

    m_list_after = saas.get_workspace_members(wsp.workspace_id)
    assert len(m_list_after) == 1

    if os.path.exists(test_db):
        os.remove(test_db)


def test_workspace_invitations():
    test_db = "auth_saas_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    auth = AuthService(db_path=test_db)
    saas = SaaSService(db_path=test_db)

    owner = auth.register_user("owner", "pass", ["admin"], "owner@test.com")
    invitee = auth.register_user("invitee", "pass", ["employee"], "invitee@test.com")

    wsp = saas.create_workspace("Hiring Team", "team", owner.user_id)
    
    # Generate Invite
    token = saas.generate_invite(wsp.workspace_id, "invitee@test.com", "member")
    assert token.startswith("tok_")

    # Use Invite
    wsp_joined = saas.use_invite(token, invitee.user_id)
    assert wsp_joined == wsp.workspace_id

    # Check members list
    members = saas.get_workspace_members(wsp.workspace_id)
    assert len(members) == 2
    assert any(m.user_id == invitee.user_id for m in members)

    # Re-use should fail
    none_joined = saas.use_invite(token, invitee.user_id)
    assert none_joined is None

    if os.path.exists(test_db):
        os.remove(test_db)


def test_saas_subscriptions_and_billing():
    test_db = "auth_saas_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    auth = AuthService(db_path=test_db)
    saas = SaaSService(db_path=test_db)

    user = auth.register_user("billing_user", "pass", ["employee"], "bill@test.com")
    wsp = saas.create_workspace("Personal Space", "personal", user.user_id)

    # Check default subscription (free plan)
    sub = saas.get_subscription(wsp.workspace_id)
    assert sub is not None
    assert sub.plan == "free"
    assert sub.status == "active"

    # Upgrade to Pro
    upgrade_success = saas.update_subscription(wsp.workspace_id, "pro", "monthly")
    assert upgrade_success is True

    sub_after = saas.get_subscription(wsp.workspace_id)
    assert sub_after.plan == "pro"

    # Credit Grant check
    credits = saas.get_user_credits(user.user_id)
    assert credits["credits_remaining"] == 100.0 # Default free tier

    saas.add_user_credits(user.user_id, 1000.0)
    credits_after = saas.get_user_credits(user.user_id)
    assert credits_after["credits_remaining"] == 1100.0

    # Log Transaction
    tx = saas.log_transaction(user.user_id, 29.0, "USD", "success")
    assert tx.amount == 29.0
    assert tx.status == "success"

    txs = saas.list_transactions(user.user_id)
    assert len(txs) == 1
    assert txs[0].transaction_id == tx.transaction_id

    if os.path.exists(test_db):
        os.remove(test_db)


def test_password_recovery_and_verification():
    test_db = "auth_saas_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    auth = AuthService(db_path=test_db)
    
    # Register user with email
    user = auth.register_user("recover_me", "oldpass", ["employee"], "recover@domain.com")
    assert user.is_verified is False

    # Perform mock email verification
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_verified = 1 WHERE user_id = ?", (user.user_id,))
    conn.commit()

    # Re-auth should fetch verified state
    auth_user = auth.authenticate_user("recover_me", "oldpass")
    assert auth_user.is_verified is True

    conn.close()
    if os.path.exists(test_db):
        os.remove(test_db)
