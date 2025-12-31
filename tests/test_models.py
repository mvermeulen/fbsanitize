"""Tests for data models."""

from datetime import datetime

import pytest
from pydantic import ValidationError

from fbsanitize.models import (
    AnalysisReport,
    ContentType,
    FacebookMessage,
    FacebookPost,
    RiskCategory,
    SanitizationAction,
    SanitizationSuggestion,
    SensitivityLevel,
)


def test_facebook_post_creation():
    """Test creating a FacebookPost."""
    post = FacebookPost(
        id="test_1",
        timestamp=datetime(2024, 1, 1),
        content="Test content",
    )

    assert post.id == "test_1"
    assert post.content == "Test content"
    assert post.content_type == ContentType.POST
    assert post.attachments == []
    assert post.reactions == {}


def test_facebook_post_with_attachments():
    """Test FacebookPost with attachments."""
    post = FacebookPost(
        id="test_1",
        content="Test",
        attachments=["photo1.jpg", "photo2.jpg"],
        reactions={"like": 5, "love": 2},
    )

    assert len(post.attachments) == 2
    assert post.reactions["like"] == 5


def test_facebook_message_creation():
    """Test creating a FacebookMessage."""
    message = FacebookMessage(
        id="msg_1",
        timestamp=datetime(2024, 1, 1),
        sender="John Doe",
        content="Hello!",
        thread_name="Test Thread",
        participants=["John Doe", "Jane Smith"],
    )

    assert message.id == "msg_1"
    assert message.sender == "John Doe"
    assert message.content == "Hello!"
    assert len(message.participants) == 2


def test_sanitization_suggestion_validation():
    """Test SanitizationSuggestion validation."""
    suggestion = SanitizationSuggestion(
        content_id="test_1",
        content_type=ContentType.POST,
        risk_category=RiskCategory.PERSONAL_INFO,
        severity=SensitivityLevel.HIGH,
        confidence=0.95,
        reasoning="Test reasoning",
        suggested_action=SanitizationAction.REDACT,
        snippet="test snippet",
    )

    assert suggestion.confidence == 0.95
    assert suggestion.severity == SensitivityLevel.HIGH


def test_sanitization_suggestion_confidence_bounds():
    """Test confidence must be between 0 and 1."""
    with pytest.raises(ValidationError):
        SanitizationSuggestion(
            content_id="test_1",
            content_type=ContentType.POST,
            risk_category=RiskCategory.PERSONAL_INFO,
            severity=SensitivityLevel.HIGH,
            confidence=1.5,  # Invalid: > 1.0
            reasoning="Test",
            suggested_action=SanitizationAction.REDACT,
            snippet="test",
        )


def test_analysis_report_creation(sample_suggestions):
    """Test creating an AnalysisReport."""
    report = AnalysisReport(
        archive_path="/path/to/archive.zip",
        model_used="llama3:8b",
        total_items_analyzed=100,
        suggestions=sample_suggestions,
    )

    assert report.total_items_analyzed == 100
    assert len(report.suggestions) == 3
    assert report.model_used == "llama3:8b"


def test_analysis_report_get_high_severity(sample_suggestions):
    """Test getting high severity suggestions."""
    report = AnalysisReport(
        archive_path="/path/to/archive.zip",
        model_used="llama3:8b",
        total_items_analyzed=100,
        suggestions=sample_suggestions,
    )

    high_severity = report.get_high_severity_suggestions()
    assert len(high_severity) == 2  # post_1 and msg_1 are high severity


def test_analysis_report_get_by_category(sample_suggestions):
    """Test getting suggestions by category."""
    report = AnalysisReport(
        archive_path="/path/to/archive.zip",
        model_used="llama3:8b",
        total_items_analyzed=100,
        suggestions=sample_suggestions,
    )

    personal_info = report.get_suggestions_by_category(RiskCategory.PERSONAL_INFO)
    assert len(personal_info) == 2

    location = report.get_suggestions_by_category(RiskCategory.LOCATION_DATA)
    assert len(location) == 1


def test_analysis_report_summary_stats(sample_suggestions):
    """Test summary statistics generation."""
    report = AnalysisReport(
        archive_path="/path/to/archive.zip",
        model_used="llama3:8b",
        total_items_analyzed=100,
        suggestions=sample_suggestions,
    )

    stats = report.get_summary_stats()

    assert stats["total_suggestions"] == 3
    assert stats["by_severity"][SensitivityLevel.HIGH] == 2
    assert stats["by_severity"][SensitivityLevel.MEDIUM] == 1
    assert stats["by_category"][RiskCategory.PERSONAL_INFO] == 2
    assert 0.0 < stats["average_confidence"] < 1.0


def test_analysis_report_empty_suggestions():
    """Test report with no suggestions."""
    report = AnalysisReport(
        archive_path="/path/to/archive.zip",
        model_used="llama3:8b",
        total_items_analyzed=100,
        suggestions=[],
    )

    stats = report.get_summary_stats()
    assert stats["total_suggestions"] == 0
    assert stats["by_severity"] == {}


def test_enum_values():
    """Test enum string values."""
    assert ContentType.POST == "post"
    assert SensitivityLevel.HIGH == "high"
    assert RiskCategory.PERSONAL_INFO == "personal_info"
    assert SanitizationAction.REDACT == "redact"
