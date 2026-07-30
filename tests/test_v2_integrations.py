import pytest
import sys
import os

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from integrations.google_workspace import google_client
from integrations.github_automation import github_client
from integrations.notion_sync import notion_client
from integrations.youtube_social import youtube_social_client
from integrations.aws_infrastructure import aws_client


def test_google_workspace_integration():
    # Test Email
    email_res = google_client.send_email("test@domain.com", "Test Subj", "Test body content")
    assert email_res["status"] == "success"
    assert email_res["recipient"] == "test@domain.com"
    
    # Test unread emails
    unread = google_client.get_unread_emails()
    assert len(unread) > 0
    assert "ceo" in unread[0]["from"]
    
    # Test Calendar
    cal_res = google_client.create_calendar_event("Sprint Review", "2026-07-30T10:00:00", 60)
    assert cal_res["status"] == "success"
    assert cal_res["event_title"] == "Sprint Review"
    
    # Test Drive
    drive_res = google_client.upload_to_drive("doc.txt", "Drive content")
    assert drive_res["status"] == "success"
    assert drive_res["filename"] == "doc.txt"
    
    # Test Sheets
    sheet_res = google_client.update_spreadsheet("sheet-123", "A1", "Sprint Complete")
    assert sheet_res["status"] == "success"
    assert sheet_res["sheet_id"] == "sheet-123"


def test_github_automation_integration():
    # Test Issue
    issue_res = github_client.create_issue("owner/repo", "Vulnerability found", "Detail logs here")
    assert issue_res["status"] == "success"
    assert "issue_url" in issue_res
    
    # Test PR
    pr_res = github_client.create_pull_request("owner/repo", "Fix security leak", "patch-1", "main")
    assert pr_res["status"] == "success"
    assert "pr_url" in pr_res
    
    # Test report
    report = github_client.generate_repository_report("owner/repo")
    assert report["status"] == "success"
    assert report["open_issues"] >= 0


def test_notion_sync_integration():
    # Test Sync Page
    sync_res = notion_client.sync_document_to_notion("page-abc", "# Docs\nSome info")
    assert sync_res["status"] == "success"
    assert sync_res["page_id"] == "page-abc"
    
    # Test DB Log
    db_res = notion_client.add_task_to_notion_db("db-xyz", "Fix auth issue", "IN_PROGRESS")
    assert db_res["status"] == "success"
    assert db_res["db_id"] == "db-xyz"


def test_youtube_social_integration():
    # Test video upload
    yt_res = youtube_social_client.upload_youtube_video("Promo clip", "path/to/clip.mp4")
    assert yt_res["status"] == "success"
    assert yt_res["video_id"] == "yt-mock-123"
    
    # Test update metadata
    meta_res = youtube_social_client.update_youtube_metadata("yt-mock-123", "New Title", "Description details")
    assert meta_res["status"] == "success"
    assert meta_res["video_id"] == "yt-mock-123"
    
    # Test Social posts
    ln_res = youtube_social_client.publish_linkedin_post("LinkedIn announcement copy")
    assert ln_res["status"] == "success"
    
    tw_res = youtube_social_client.publish_tweet("Tweet update")
    assert tw_res["status"] == "success"


def test_aws_infrastructure_integration():
    # Test S3 upload
    s3_res = aws_client.upload_backup_to_s3("backup.tar.gz", "production-bucket")
    assert s3_res["status"] == "success"
    assert s3_res["bucket"] == "production-bucket"
    
    # Test Secrets Manager
    sec_res = aws_client.fetch_secrets_manager("db_credentials")
    assert sec_res["status"] == "success"
    assert sec_res["secret_value"] == "mock_secret"
    
    # Test CloudWatch logging
    cw_res = aws_client.log_to_cloudwatch("audit-logs", "api-stream", "Operational backup successfully processed.")
    assert cw_res["status"] == "success"
