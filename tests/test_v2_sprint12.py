import pytest
import os
import sys
import sqlite3
import base64
import tarfile

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.auth.audit_service import AuditService, AuditLogEntry, SSOConfig


def test_audit_database_initialization():
    test_db = "auth_audit_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = AuditService(db_path=test_db)

    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cursor.fetchall()]
    
    assert "audit_logs" in tables
    assert "sso_configurations" in tables

    conn.close()
    if os.path.exists(test_db):
        os.remove(test_db)


def test_audit_logging_mechanism():
    test_db = "auth_audit_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = AuditService(db_path=test_db)

    # 1. Log Event
    entry = service.log_event(
        action="USER_LOGIN_TEST",
        user_id="user-123",
        ip_address="192.168.1.1",
        status="SUCCESS"
    )
    assert entry.action == "USER_LOGIN_TEST"
    assert entry.status == "SUCCESS"
    assert entry.user_id == "user-123"

    # 2. List Logs
    logs = service.list_logs(limit=10)
    assert len(logs) == 1
    assert logs[0].log_id == entry.log_id

    if os.path.exists(test_db):
        os.remove(test_db)


def test_sso_credentials_saving_and_fetching():
    test_db = "auth_audit_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = AuditService(db_path=test_db)

    # 1. Save SSO config
    cfg = service.save_sso_config(
        workspace_id="wsp-sso-111",
        provider_name="okta",
        client_id="client-okta-1",
        client_secret="secure_secret_123",
        tenant_id="tenant-id-123",
        metadata_url="https://okta.meta/url"
    )
    assert cfg.client_id == "client-okta-1"
    assert cfg.provider_name == "okta"

    # Check secret was encrypted/obfuscated in SQLite
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("SELECT client_secret_encrypted FROM sso_configurations WHERE workspace_id = 'wsp-sso-111'")
    db_val = cursor.fetchone()[0]
    conn.close()

    assert db_val != "secure_secret_123"
    assert base64.b64decode(db_val.encode("utf-8")).decode("utf-8") == "secure_secret_123"

    # 2. Fetch SSO config
    loaded = service.get_sso_config("wsp-sso-111")
    assert loaded is not None
    assert loaded.client_id == "client-okta-1"
    assert loaded.tenant_id == "tenant-id-123"

    if os.path.exists(test_db):
        os.remove(test_db)


def test_python_tarball_database_backup_generation():
    test_db = "auth_audit_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    # Create a mock database file to test backup tar adding
    with open(test_db, "w") as f:
        f.write("mock db content")

    service = AuditService(db_path=test_db)

    backup_filepath = "tests/test_backup.tar.gz"
    if os.path.exists(backup_filepath):
        os.remove(backup_filepath)

    # Trigger backup
    success = service.create_database_backup(backup_filepath)
    assert success is True
    assert os.path.exists(backup_filepath)

    # Verify tar contents
    with tarfile.open(backup_filepath, "r:gz") as tar:
        members = tar.getnames()
        # Verify it zips databases
        assert any("auth_audit_test.db" in m or "auth.db" in m for m in members)

    # Cleanup
    if os.path.exists(test_db):
        os.remove(test_db)
    if os.path.exists(backup_filepath):
        os.remove(backup_filepath)
