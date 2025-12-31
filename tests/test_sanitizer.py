"""Tests for content sanitizer."""

import json
from pathlib import Path

import pytest

from fbsanitize.models import SanitizationAction
from fbsanitize.sanitizer import FacebookSanitizer, SanitizerError


def test_sanitizer_init(sample_config):
    """Test initializing sanitizer."""
    sanitizer = FacebookSanitizer(sample_config)
    assert sanitizer.config == sample_config


def test_create_backup(sample_config, temp_dir):
    """Test creating backup of archive."""
    sanitizer = FacebookSanitizer(sample_config)

    # Create a test archive
    archive_path = temp_dir / "test_archive.zip"
    archive_path.write_text("test content")

    backup_path = sanitizer.create_backup(archive_path)

    assert backup_path.exists()
    assert "backup" in backup_path.name
    assert backup_path.read_text() == "test content"


def test_create_backup_disabled(sample_config, temp_dir):
    """Test backup creation when disabled."""
    sample_config.sanitization.backup_enabled = False
    sanitizer = FacebookSanitizer(sample_config)

    archive_path = temp_dir / "test_archive.zip"
    archive_path.write_text("test content")

    backup_path = sanitizer.create_backup(archive_path)

    # Should return original path when disabled
    assert backup_path == archive_path


def test_create_backup_error(sample_config, temp_dir):
    """Test backup creation error handling."""
    sanitizer = FacebookSanitizer(sample_config)

    # Try to backup non-existent file
    archive_path = temp_dir / "nonexistent.zip"

    with pytest.raises(SanitizerError, match="Backup failed"):
        sanitizer.create_backup(archive_path)


def test_sanitize_content_redact(sample_config, sample_suggestions):
    """Test redacting content."""
    sanitizer = FacebookSanitizer(sample_config)

    content = "Call me at 555-1234"
    # Get redact suggestion
    redact_suggestion = [s for s in sample_suggestions if s.suggested_action == SanitizationAction.REDACT][0]

    sanitized = sanitizer.sanitize_content(content, [redact_suggestion])

    assert "[REDACTED]" in sanitized
    assert "555-1234" not in sanitized


def test_sanitize_content_remove(sample_config, sample_suggestions):
    """Test removing content."""
    sanitizer = FacebookSanitizer(sample_config)

    content = "My SSN is 123-45-6789"
    # Get remove suggestion
    remove_suggestion = [s for s in sample_suggestions if s.suggested_action == SanitizationAction.REMOVE][0]

    sanitized = sanitizer.sanitize_content(content, [remove_suggestion])

    assert sanitized == "[CONTENT REMOVED]"


def test_sanitize_content_anonymize(sample_config, sample_suggestions):
    """Test anonymizing content."""
    sanitizer = FacebookSanitizer(sample_config)

    content = "Had lunch at 123 Main Street"
    # Get anonymize suggestion
    anonymize_suggestion = [s for s in sample_suggestions if s.suggested_action == SanitizationAction.ANONYMIZE][0]

    sanitized = sanitizer.sanitize_content(content, [anonymize_suggestion])

    assert "a restaurant" in sanitized
    assert "123 Main Street" not in sanitized


def test_sanitize_content_no_suggestions(sample_config):
    """Test sanitizing content with no suggestions."""
    sanitizer = FacebookSanitizer(sample_config)

    content = "This is safe content"
    sanitized = sanitizer.sanitize_content(content, [])

    assert sanitized == content


def test_sanitize_posts(sample_config, sample_posts, sample_suggestions):
    """Test sanitizing posts."""
    sanitizer = FacebookSanitizer(sample_config)

    sanitized_posts = sanitizer.sanitize_posts(sample_posts, sample_suggestions)

    assert len(sanitized_posts) == len(sample_posts)

    # First post should be sanitized (has suggestions)
    assert sanitized_posts[0].content != sample_posts[0].content

    # Second post should be unchanged (no suggestions)
    assert sanitized_posts[1].content == sample_posts[1].content


def test_sanitize_messages(sample_config, sample_messages, sample_suggestions):
    """Test sanitizing messages."""
    sanitizer = FacebookSanitizer(sample_config)

    sanitized_messages = sanitizer.sanitize_messages(sample_messages, sample_suggestions)

    assert len(sanitized_messages) == len(sample_messages)

    # First message should be sanitized
    assert sanitized_messages[0].content == "[CONTENT REMOVED]"

    # Second message should be unchanged
    assert sanitized_messages[1].content == sample_messages[1].content


def test_generate_change_log(sample_config, sample_posts, sample_messages, sample_suggestions):
    """Test generating change log."""
    from fbsanitize.analyzer import FacebookAnalyzer

    sanitizer = FacebookSanitizer(sample_config)

    # Create a report
    from fbsanitize.models import AnalysisReport

    report = AnalysisReport(
        archive_path="/path/to/archive.zip",
        model_used="llama3:8b",
        total_items_analyzed=5,
        suggestions=sample_suggestions,
    )

    change_log = sanitizer.generate_change_log(report)

    assert change_log["total_changes"] == 3
    assert "changes_by_action" in change_log
    assert "changes_by_severity" in change_log
    assert "changes_by_category" in change_log
    assert len(change_log["detailed_changes"]) == 3


def test_generate_change_log_save_to_file(sample_config, temp_dir):
    """Test saving change log to file."""
    from fbsanitize.models import AnalysisReport

    sanitizer = FacebookSanitizer(sample_config)

    report = AnalysisReport(
        archive_path="/path/to/archive.zip",
        model_used="llama3:8b",
        total_items_analyzed=5,
        suggestions=[],
    )

    output_path = temp_dir / "change_log.json"
    change_log = sanitizer.generate_change_log(report, output_path)

    assert output_path.exists()

    with open(output_path) as f:
        saved_log = json.load(f)

    assert saved_log["total_changes"] == 0


def test_preview_sanitization(sample_config, sample_posts, sample_messages, sample_suggestions):
    """Test previewing sanitization."""
    from fbsanitize.models import AnalysisReport

    sanitizer = FacebookSanitizer(sample_config)

    report = AnalysisReport(
        archive_path="/path/to/archive.zip",
        model_used="llama3:8b",
        total_items_analyzed=5,
        suggestions=sample_suggestions,
    )

    preview = sanitizer.preview_sanitization(sample_posts, sample_messages, report)

    assert preview["total_items"] == 5
    assert preview["items_to_change"] == 2  # post_1 and msg_1
    assert "summary" in preview
    assert "examples" in preview
    assert len(preview["examples"]) > 0


def test_preview_sanitization_shows_before_after(sample_config, sample_posts, sample_messages, sample_suggestions):
    """Test preview shows before and after content."""
    from fbsanitize.models import AnalysisReport

    sanitizer = FacebookSanitizer(sample_config)

    report = AnalysisReport(
        archive_path="/path/to/archive.zip",
        model_used="llama3:8b",
        total_items_analyzed=5,
        suggestions=sample_suggestions,
    )

    preview = sanitizer.preview_sanitization(sample_posts, sample_messages, report)

    # Check first example has before/after
    example = preview["examples"][0]
    assert "before" in example
    assert "after" in example
    assert "suggestions" in example
    assert example["before"] != example["after"]


def test_preview_sanitization_max_examples(sample_config, sample_posts, sample_messages):
    """Test preview limits number of examples."""
    from fbsanitize.models import AnalysisReport, SanitizationSuggestion, ContentType, RiskCategory, SensitivityLevel, SanitizationAction

    # Create many suggestions
    suggestions = []
    for i in range(10):
        suggestions.append(
            SanitizationSuggestion(
                content_id=f"post_{i}",
                content_type=ContentType.POST,
                risk_category=RiskCategory.PERSONAL_INFO,
                severity=SensitivityLevel.HIGH,
                confidence=0.9,
                reasoning="Test",
                suggested_action=SanitizationAction.REDACT,
                snippet="test",
            )
        )

    sanitizer = FacebookSanitizer(sample_config)

    report = AnalysisReport(
        archive_path="/path/to/archive.zip",
        model_used="llama3:8b",
        total_items_analyzed=10,
        suggestions=suggestions,
    )

    preview = sanitizer.preview_sanitization(sample_posts, sample_messages, report)

    # Should limit to 5 examples
    assert len(preview["examples"]) <= 5
