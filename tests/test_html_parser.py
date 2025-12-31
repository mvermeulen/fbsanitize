"""Additional tests for HTML parser functionality."""

import tempfile
import zipfile
from pathlib import Path

import pytest

from fbsanitize.extractor import FacebookDataExtractor


def test_parse_posts_html(temp_dir):
    """Test parsing posts from HTML format."""
    # Create a sample HTML file with Facebook post structure
    html_content = """
    <!DOCTYPE html>
    <html>
    <body>
        <section class="_a6-g">
            <div class="_2pin">
                <div>This is a test post about cycling and technology.</div>
            </div>
            <footer class="_3-94">
                <div class="_a72d">Feb 09, 2025 4:57:56 am</div>
            </footer>
        </section>
        <section class="_a6-g">
            <div class="_2pin">
                <div>Another post with some content.</div>
            </div>
            <footer class="_3-94">
                <div class="_a72d">Feb 08, 2025 11:14:48 am</div>
            </footer>
        </section>
    </body>
    </html>
    """

    # Create archive with HTML structure
    archive_path = temp_dir / "test_html.zip"
    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr(
            "your_facebook_activity/posts/your_posts.html",
            html_content
        )

    extractor = FacebookDataExtractor(archive_path)
    data_dir = extractor.extract(temp_dir / "extracted")
    posts = extractor.parse_posts(data_dir)

    assert len(posts) == 2
    assert "cycling and technology" in posts[0].content
    assert "Another post" in posts[1].content
    assert posts[0].timestamp is not None
    assert posts[1].timestamp is not None


def test_parse_html_timestamp_formats(temp_dir):
    """Test parsing different HTML timestamp formats."""
    html_content = """
    <section class="_a6-g">
        <div class="_2pin"><div>Post 1</div></div>
        <footer class="_3-94">
            <div class="_a72d">Feb 09, 2025 4:57:56 am</div>
        </footer>
    </section>
    <section class="_a6-g">
        <div class="_2pin"><div>Post 2</div></div>
        <footer class="_3-94">
            <div class="_a72d">Feb 08, 2025 11:14 am</div>
        </footer>
    </section>
    <section class="_a6-g">
        <div class="_2pin"><div>Post 3</div></div>
        <footer class="_3-94">
            <div class="_a72d">Feb 07, 2025</div>
        </footer>
    </section>
    """

    archive_path = temp_dir / "test_timestamps.zip"
    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr(
            "your_facebook_activity/posts/posts.html",
            html_content
        )

    extractor = FacebookDataExtractor(archive_path)
    data_dir = extractor.extract(temp_dir / "extracted")
    posts = extractor.parse_posts(data_dir)

    assert len(posts) == 3
    # All should have timestamps parsed
    assert all(p.timestamp is not None for p in posts)


def test_parse_html_with_images(temp_dir):
    """Test parsing HTML posts with image attachments."""
    html_content = """
    <section class="_a6-g">
        <div class="_2pin"><div>Post with images</div></div>
        <img src="path/to/image1.jpg" class="_a6_o" />
        <img src="path/to/image2.jpg" class="_a6_o" />
        <footer class="_3-94">
            <div class="_a72d">Feb 09, 2025 4:57:56 am</div>
        </footer>
    </section>
    """

    archive_path = temp_dir / "test_images.zip"
    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr(
            "your_facebook_activity/posts/posts.html",
            html_content
        )

    extractor = FacebookDataExtractor(archive_path)
    data_dir = extractor.extract(temp_dir / "extracted")
    posts = extractor.parse_posts(data_dir)

    assert len(posts) == 1
    assert len(posts[0].attachments) == 2
    assert "image1.jpg" in posts[0].attachments[0]
    assert "image2.jpg" in posts[0].attachments[1]


def test_parse_html_empty_posts_skipped(temp_dir):
    """Test that HTML posts with no content are skipped."""
    html_content = """
    <section class="_a6-g">
        <div class="_2pin"><div>Valid post</div></div>
        <footer class="_3-94">
            <div class="_a72d">Feb 09, 2025 4:57:56 am</div>
        </footer>
    </section>
    <section class="_a6-g">
        <div class="_2pin"><div></div></div>
        <footer class="_3-94">
            <div class="_a72d">Feb 08, 2025 11:14 am</div>
        </footer>
    </section>
    """

    archive_path = temp_dir / "test_empty.zip"
    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr(
            "your_facebook_activity/posts/posts.html",
            html_content
        )

    extractor = FacebookDataExtractor(archive_path)
    data_dir = extractor.extract(temp_dir / "extracted")
    posts = extractor.parse_posts(data_dir)

    assert len(posts) == 1
    assert posts[0].content == "Valid post"


def test_parse_both_json_and_html(temp_dir):
    """Test that extractor handles both JSON and HTML formats."""
    # Create archive with both formats
    archive_path = temp_dir / "test_mixed.zip"

    json_data = [
        {
            "timestamp": 1704110400,
            "data": [{"post": "JSON post"}]
        }
    ]

    html_content = """
    <section class="_a6-g">
        <div class="_2pin"><div>HTML post</div></div>
        <footer class="_3-94">
            <div class="_a72d">Feb 09, 2025 4:57:56 am</div>
        </footer>
    </section>
    """

    import json
    with zipfile.ZipFile(archive_path, "w") as zf:
        zf.writestr("posts/your_posts_1.json", json.dumps(json_data))
        zf.writestr(
            "your_facebook_activity/posts/posts.html",
            html_content
        )

    extractor = FacebookDataExtractor(archive_path)
    data_dir = extractor.extract(temp_dir / "extracted")
    posts = extractor.parse_posts(data_dir)

    # Should have posts from both formats
    assert len(posts) == 2
    contents = [p.content for p in posts]
    assert "JSON post" in contents
    assert "HTML post" in contents
