"""
AIOS External Integrations (v2.0)
Exposes Google Workspace, GitHub, Notion, YouTube/Social, and AWS SDK clients.
"""
from integrations.google_workspace import google_client, GoogleWorkspaceClient
from integrations.github_automation import github_client, GitHubClient
from integrations.notion_sync import notion_client, NotionClient
from integrations.youtube_social import youtube_social_client, YouTubeSocialClient
from integrations.aws_infrastructure import aws_client, AWSInfrastructureClient

__all__ = [
    "google_client", "GoogleWorkspaceClient",
    "github_client", "GitHubClient",
    "notion_client", "NotionClient",
    "youtube_social_client", "YouTubeSocialClient",
    "aws_client", "AWSInfrastructureClient"
]
