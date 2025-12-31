"""Tests for ZIP extraction and Facebook data parsing."""

import json
import zipfile
from pathlib import Path

import pytest

from fbsanitize.extractor import ExtractionError, FacebookDataExtractor


def test_extractor_init_valid_archive(sample_zip_archive):
    """Test initializing extractor with valid archive."""
    extractor = FacebookDataExtractor(sample_zip_archive)
    assert extractor.archive_path == sample_zip_archive


def test_extractor_init_missing_archive(temp_dir):
    """Test initializing extractor with missing archive."""
    missing_path = temp_dir / "nonexistent.zip"

    with pytest.raises(ExtractionError, match="Archive not found"):
        FacebookDataExtractor(missing_path)


def test_extract_valid_archive(sample_zip_archive, temp_dir):
    """Test extracting a valid ZIP archive."""
    extractor = FacebookDataExtractor(sample_zip_archive)
    output_dir = temp_dir / "extracted"

    result = extractor.extract(output_dir)

    assert result == output_dir
    assert output_dir.exists()
    assert (output_dir / "posts").exists()
    assert (output_dir / "messages").exists()


def test_extract_creates_default_directory(sample_zip_archive):
    """Test extraction creates default directory if none specified."""
    extractor = FacebookDataExtractor(sample_zip_archive)
    result = extractor.extract()

    assert result.exists()
    assert "facebook_data_" in str(result)


def test_extract_invalid_zip(temp_dir):
    """Test extracting an invalid ZIP file."""
    invalid_zip = temp_dir / "invalid.zip"
    invalid_zip.write_text("not a zip file")

    extractor = FacebookDataExtractor(invalid_zip)

    with pytest.raises(ExtractionError, match="Invalid ZIP file"):
        extractor.extract()


def test_parse_posts(sample_zip_archive, temp_dir):
    """Test parsing posts from extracted data."""
    extractor = FacebookDataExtractor(sample_zip_archive)
    data_dir = extractor.extract(temp_dir / "data")

    posts = extractor.parse_posts(data_dir)

    assert len(posts) == 2
    assert posts[0].content == "This is a test post"
    assert posts[1].content == "Another post"
    assert len(posts[1].attachments) == 1


def test_parse_posts_missing_directory(temp_dir):
    """Test parsing posts from missing directory."""
    # Create a fake archive first
    fake_archive = temp_dir / "fake.zip"
    fake_archive.write_text("fake")
    
    extractor = FacebookDataExtractor(fake_archive)

    posts = extractor.parse_posts(temp_dir / "nonexistent")

    assert posts == []


def test_parse_posts_with_different_formats(temp_dir):
    """Test parsing posts with different JSON formats."""
    # Create a ZIP with posts in different formats
    archive_path = temp_dir / "test.zip"

    posts_data = [
        {"timestamp": 1704110400, "data": [{"post": "Format 1"}]},
        {"timestamp": 1704196800, "title": "Format 2"},
        {"timestamp": 1704283200, "post": "Format 3"},
    ]

    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr("posts/your_posts_1.json", json.dumps(posts_data))

    extractor = FacebookDataExtractor(archive_path)
    data_dir = extractor.extract(temp_dir / "data")
    posts = extractor.parse_posts(data_dir)

    assert len(posts) == 3


def test_parse_posts_empty_content_skipped(temp_dir):
    """Test that posts with empty content are skipped."""
    archive_path = temp_dir / "test.zip"

    posts_data = [
        {"timestamp": 1704110400, "data": [{"post": "Valid post"}]},
        {"timestamp": 1704196800, "data": []},  # Empty
        {"timestamp": 1704283200},  # No content
    ]

    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr("posts/your_posts_1.json", json.dumps(posts_data))

    extractor = FacebookDataExtractor(archive_path)
    data_dir = extractor.extract(temp_dir / "data")
    posts = extractor.parse_posts(data_dir)

    assert len(posts) == 1
    assert posts[0].content == "Valid post"


def test_parse_messages(sample_zip_archive, temp_dir):
    """Test parsing messages from extracted data."""
    extractor = FacebookDataExtractor(sample_zip_archive)
    data_dir = extractor.extract(temp_dir / "data")

    messages = extractor.parse_messages(data_dir)

    assert len(messages) == 2
    assert messages[0].sender == "Alice"
    assert messages[0].content == "Hello Bob!"
    assert messages[1].sender == "Bob"
    assert messages[1].content == "Hi Alice!"
    assert messages[0].thread_name == "Test Conversation"


def test_parse_messages_missing_directory(temp_dir):
    """Test parsing messages from missing directory."""
    # Create a fake archive first
    fake_archive = temp_dir / "fake.zip"
    fake_archive.write_text("fake")
    
    extractor = FacebookDataExtractor(fake_archive)

    messages = extractor.parse_messages(temp_dir / "nonexistent")

    assert messages == []


def test_parse_messages_empty_content_skipped(temp_dir):
    """Test that messages with empty content are skipped."""
    archive_path = temp_dir / "test.zip"

    messages_data = {
        "title": "Test",
        "participants": [{"name": "Alice"}],
        "messages": [
            {"sender_name": "Alice", "timestamp_ms": 1704110400000, "content": "Hi"},
            {"sender_name": "Alice", "timestamp_ms": 1704110460000},  # No content
        ],
    }

    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr(
            "messages/inbox/test/message_1.json", json.dumps(messages_data)
        )

    extractor = FacebookDataExtractor(archive_path)
    data_dir = extractor.extract(temp_dir / "data")
    messages = extractor.parse_messages(data_dir)

    assert len(messages) == 1


def test_extract_and_parse(sample_zip_archive, temp_dir):
    """Test complete extraction and parsing workflow."""
    extractor = FacebookDataExtractor(sample_zip_archive)

    posts, messages = extractor.extract_and_parse(temp_dir / "data")

    assert len(posts) == 2
    assert len(messages) == 2


def test_parse_invalid_json(temp_dir):
    """Test handling of invalid JSON files."""
    archive_path = temp_dir / "test.zip"

    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr("posts/your_posts_1.json", "invalid json{{{")

    extractor = FacebookDataExtractor(archive_path)
    data_dir = extractor.extract(temp_dir / "data")
    posts = extractor.parse_posts(data_dir)

    # Should handle gracefully and return empty list
    assert posts == []
