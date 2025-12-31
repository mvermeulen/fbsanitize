"""Pytest fixtures for fbsanitize tests."""

import json
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import pytest

from fbsanitize.config import Config
from fbsanitize.models import (
    ContentType,
    FacebookMessage,
    FacebookPost,
    RiskCategory,
    SanitizationAction,
    SanitizationSuggestion,
    SensitivityLevel,
)


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_config():
    """Create a sample configuration."""
    return Config()


@pytest.fixture
def sample_posts() -> List[FacebookPost]:
    """Create sample Facebook posts."""
    return [
        FacebookPost(
            id="post_1",
            timestamp=datetime(2024, 1, 1, 12, 0, 0),
            content="Just had lunch at 123 Main Street. My phone is 555-1234.",
            content_type=ContentType.POST,
        ),
        FacebookPost(
            id="post_2",
            timestamp=datetime(2024, 1, 2, 14, 0, 0),
            content="Great day at the park!",
            content_type=ContentType.POST,
        ),
        FacebookPost(
            id="post_3",
            timestamp=datetime(2024, 1, 3, 16, 0, 0),
            content="My controversial opinion about politics...",
            content_type=ContentType.POST,
        ),
    ]


@pytest.fixture
def sample_messages() -> List[FacebookMessage]:
    """Create sample Facebook messages."""
    return [
        FacebookMessage(
            id="msg_1",
            timestamp=datetime(2024, 1, 1, 10, 0, 0),
            sender="John Doe",
            content="Hey, my SSN is 123-45-6789",
            thread_name="Chat with John",
            participants=["John Doe", "Me"],
        ),
        FacebookMessage(
            id="msg_2",
            timestamp=datetime(2024, 1, 2, 11, 0, 0),
            sender="Jane Smith",
            content="See you tomorrow!",
            thread_name="Chat with Jane",
            participants=["Jane Smith", "Me"],
        ),
    ]


@pytest.fixture
def sample_suggestions() -> List[SanitizationSuggestion]:
    """Create sample sanitization suggestions."""
    return [
        SanitizationSuggestion(
            content_id="post_1",
            content_type=ContentType.POST,
            risk_category=RiskCategory.PERSONAL_INFO,
            severity=SensitivityLevel.HIGH,
            confidence=0.95,
            reasoning="Contains phone number",
            suggested_action=SanitizationAction.REDACT,
            snippet="555-1234",
            alternative_text="[REDACTED]",
        ),
        SanitizationSuggestion(
            content_id="post_1",
            content_type=ContentType.POST,
            risk_category=RiskCategory.LOCATION_DATA,
            severity=SensitivityLevel.MEDIUM,
            confidence=0.85,
            reasoning="Contains specific address",
            suggested_action=SanitizationAction.ANONYMIZE,
            snippet="123 Main Street",
            alternative_text="a restaurant",
        ),
        SanitizationSuggestion(
            content_id="msg_1",
            content_type=ContentType.MESSAGE,
            risk_category=RiskCategory.PERSONAL_INFO,
            severity=SensitivityLevel.HIGH,
            confidence=0.99,
            reasoning="Contains SSN",
            suggested_action=SanitizationAction.REMOVE,
            snippet="SSN is 123-45-6789",
        ),
    ]


@pytest.fixture
def sample_facebook_data() -> Dict:
    """Create sample Facebook data structure."""
    return {
        "posts": [
            {
                "timestamp": 1704110400,  # 2024-01-01 12:00:00
                "data": [{"post": "This is a test post"}],
                "attachments": [],
            },
            {
                "timestamp": 1704196800,  # 2024-01-02 12:00:00
                "title": "Another post",
                "attachments": [
                    {"data": [{"media": {"uri": "photo.jpg"}}]}
                ],
            },
        ],
        "messages": {
            "title": "Test Conversation",
            "participants": [{"name": "Alice"}, {"name": "Bob"}],
            "messages": [
                {
                    "sender_name": "Alice",
                    "timestamp_ms": 1704110400000,
                    "content": "Hello Bob!",
                },
                {
                    "sender_name": "Bob",
                    "timestamp_ms": 1704110460000,
                    "content": "Hi Alice!",
                },
            ],
        },
    }


@pytest.fixture
def sample_zip_archive(temp_dir, sample_facebook_data):
    """Create a sample Facebook ZIP archive."""
    archive_path = temp_dir / "facebook_data.zip"

    with zipfile.ZipFile(archive_path, "w") as zf:
        # Create posts directory
        posts_dir = "posts"
        posts_file = f"{posts_dir}/your_posts_1.json"
        zf.writestr(posts_file, json.dumps(sample_facebook_data["posts"]))

        # Create messages directory
        messages_dir = "messages/inbox/conversation_1"
        messages_file = f"{messages_dir}/message_1.json"
        zf.writestr(messages_file, json.dumps(sample_facebook_data["messages"]))

    return archive_path


@pytest.fixture
def mock_ollama_response():
    """Create a mock Ollama response."""
    return {
        "response": json.dumps([
            {
                "risk_category": "personal_info",
                "severity": "high",
                "confidence": 0.95,
                "reasoning": "Contains personal information",
                "suggested_action": "redact",
                "snippet": "test snippet",
                "alternative_text": "[REDACTED]",
            }
        ])
    }


@pytest.fixture
def empty_ollama_response():
    """Create an empty Ollama response (no issues found)."""
    return {"response": "[]"}
