"""ZIP extraction and Facebook data parsing."""

import json
import logging
import re
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from bs4 import BeautifulSoup

from fbsanitize.models import (
    ContentType,
    FacebookMessage,
    FacebookPost,
)

logger = logging.getLogger(__name__)


class ExtractionError(Exception):
    """Error during ZIP extraction or data parsing."""

    pass


class FacebookDataExtractor:
    """Extract and parse Facebook data from ZIP archives."""

    def __init__(self, archive_path: Path):
        """Initialize extractor with archive path.

        Args:
            archive_path: Path to the Facebook ZIP archive
        """
        self.archive_path = Path(archive_path)
        if not self.archive_path.exists():
            raise ExtractionError(f"Archive not found: {archive_path}")

    def extract(self, output_dir: Optional[Path] = None) -> Path:
        """Extract ZIP archive to output directory.

        Args:
            output_dir: Directory to extract to (default: temp directory)

        Returns:
            Path to extracted directory

        Raises:
            ExtractionError: If extraction fails
        """
        if output_dir is None:
            output_dir = Path(f"facebook_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}")

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        try:
            with zipfile.ZipFile(self.archive_path, "r") as zip_ref:
                zip_ref.extractall(output_dir)
            logger.info(f"Extracted archive to {output_dir}")
            return output_dir
        except zipfile.BadZipFile as e:
            raise ExtractionError(f"Invalid ZIP file: {e}")
        except Exception as e:
            raise ExtractionError(f"Extraction failed: {e}")

    def parse_posts(self, data_dir: Path) -> List[FacebookPost]:
        """Parse posts from extracted Facebook data.

        Supports both JSON and HTML formats.

        Args:
            data_dir: Directory containing extracted Facebook data

        Returns:
            List of FacebookPost objects
        """
        posts = []

        # Try JSON format first (posts/your_posts_*.json)
        posts_dir = data_dir / "posts"
        if posts_dir.exists():
            for json_file in posts_dir.glob("your_posts_*.json"):
                try:
                    posts.extend(self._parse_posts_file(json_file))
                except Exception as e:
                    logger.error(f"Error parsing {json_file}: {e}")

        # Try HTML format (your_facebook_activity/posts/*.html)
        html_posts_dir = data_dir / "your_facebook_activity" / "posts"
        if html_posts_dir.exists():
            for html_file in html_posts_dir.glob("*.html"):
                # Skip media directories
                if html_file.is_file():
                    try:
                        posts.extend(self._parse_posts_html(html_file))
                    except Exception as e:
                        logger.error(f"Error parsing {html_file}: {e}")

        logger.info(f"Parsed {len(posts)} posts")
        return posts

    def _parse_posts_file(self, json_file: Path) -> List[FacebookPost]:
        """Parse a single posts JSON file."""
        posts = []

        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Facebook post structure varies, handle common formats
            post_list = data if isinstance(data, list) else data.get("posts", [])

            for item in post_list:
                try:
                    post = self._parse_post_item(item)
                    if post:
                        posts.append(post)
                except Exception as e:
                    logger.debug(f"Error parsing post item: {e}")

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in {json_file}: {e}")
        except Exception as e:
            logger.error(f"Error reading {json_file}: {e}")

        return posts

    def _parse_post_item(self, item: Dict[str, Any]) -> Optional[FacebookPost]:
        """Parse a single post item from JSON."""
        # Extract timestamp
        timestamp = None
        if "timestamp" in item:
            try:
                timestamp = datetime.fromtimestamp(item["timestamp"])
            except (ValueError, TypeError):
                pass

        # Extract content - Facebook uses different field names
        content = ""
        if "data" in item:
            for data_item in item.get("data", []):
                if "post" in data_item:
                    content = data_item["post"]
                    break

        # Some exports use 'title' or 'post' directly
        if not content:
            content = item.get("title", item.get("post", ""))

        # Skip empty posts
        if not content:
            return None

        # Generate ID from timestamp and content hash
        post_id = f"post_{hash(content)}_{item.get('timestamp', 0)}"

        # Extract attachments
        attachments = []
        if "attachments" in item:
            for attachment in item.get("attachments", []):
                if "data" in attachment:
                    for data in attachment["data"]:
                        if "media" in data:
                            attachments.append(data["media"].get("uri", ""))

        return FacebookPost(
            id=post_id,
            timestamp=timestamp,
            content=content,
            content_type=ContentType.POST,
            attachments=attachments,
            metadata={"raw": item},
        )

    def _parse_posts_html(self, html_file: Path) -> List[FacebookPost]:
        """Parse posts from HTML file.

        Args:
            html_file: Path to HTML file containing posts

        Returns:
            List of FacebookPost objects
        """
        posts = []

        try:
            with open(html_file, "r", encoding="utf-8") as f:
                html_content = f.read()

            soup = BeautifulSoup(html_content, "lxml")

            # Find all post sections
            post_sections = soup.find_all("section", class_="_a6-g")

            for section in post_sections:
                try:
                    post = self._parse_html_post_section(section)
                    if post:
                        posts.append(post)
                except Exception as e:
                    logger.debug(f"Error parsing HTML post section: {e}")

        except Exception as e:
            logger.error(f"Error reading HTML file {html_file}: {e}")

        return posts

    def _parse_html_post_section(self, section) -> Optional[FacebookPost]:
        """Parse a single post section from HTML.

        Args:
            section: BeautifulSoup section element

        Returns:
            FacebookPost object or None
        """
        # Extract content from div with class _2pin
        content_divs = section.find_all("div", class_="_2pin")
        content_parts = []

        for div in content_divs:
            text = div.get_text(strip=True)
            if text and text not in content_parts:
                content_parts.append(text)

        content = " ".join(content_parts)

        if not content:
            return None

        # Extract timestamp from footer
        timestamp = None
        footer = section.find("footer", class_="_3-94")
        if footer:
            time_div = footer.find("div", class_="_a72d")
            if time_div:
                time_str = time_div.get_text(strip=True)
                timestamp = self._parse_html_timestamp(time_str)

        # Generate ID from content hash and timestamp
        timestamp_val = int(timestamp.timestamp()) if timestamp else 0
        post_id = f"post_html_{hash(content)}_{timestamp_val}"

        # Extract attachments (image links)
        attachments = []
        img_tags = section.find_all("img", class_="_a6_o")
        for img in img_tags:
            src = img.get("src", "")
            if src:
                attachments.append(src)

        return FacebookPost(
            id=post_id,
            timestamp=timestamp,
            content=content,
            content_type=ContentType.POST,
            attachments=attachments,
            metadata={"source": "html"},
        )

    def _parse_html_timestamp(self, time_str: str) -> Optional[datetime]:
        """Parse timestamp from HTML format.

        Args:
            time_str: Timestamp string like "Feb 09, 2025 4:57:56 am"

        Returns:
            datetime object or None
        """
        try:
            # Try common Facebook HTML timestamp formats
            formats = [
                "%b %d, %Y %I:%M:%S %p",  # Feb 09, 2025 4:57:56 am
                "%b %d, %Y %I:%M %p",     # Feb 09, 2025 4:57 am
                "%b %d, %Y",              # Feb 09, 2025
            ]

            for fmt in formats:
                try:
                    return datetime.strptime(time_str, fmt)
                except ValueError:
                    continue

        except Exception as e:
            logger.debug(f"Error parsing timestamp '{time_str}': {e}")

        return None

    def parse_messages(self, data_dir: Path) -> List[FacebookMessage]:
        """Parse messages from extracted Facebook data.

        Args:
            data_dir: Directory containing extracted Facebook data

        Returns:
            List of FacebookMessage objects
        """
        messages = []

        # Messages are typically in messages/inbox/*/message_*.json
        messages_dir = data_dir / "messages" / "inbox"
        if not messages_dir.exists():
            logger.warning(f"Messages directory not found: {messages_dir}")
            return messages

        for thread_dir in messages_dir.iterdir():
            if thread_dir.is_dir():
                for json_file in thread_dir.glob("message_*.json"):
                    try:
                        messages.extend(self._parse_messages_file(json_file))
                    except Exception as e:
                        logger.error(f"Error parsing {json_file}: {e}")

        logger.info(f"Parsed {len(messages)} messages")
        return messages

    def _parse_messages_file(self, json_file: Path) -> List[FacebookMessage]:
        """Parse a single messages JSON file."""
        messages = []

        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            thread_name = data.get("title", "Unknown")
            participants = [p.get("name", "Unknown") for p in data.get("participants", [])]

            for msg in data.get("messages", []):
                try:
                    message = self._parse_message_item(msg, thread_name, participants)
                    if message:
                        messages.append(message)
                except Exception as e:
                    logger.debug(f"Error parsing message item: {e}")

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in {json_file}: {e}")
        except Exception as e:
            logger.error(f"Error reading {json_file}: {e}")

        return messages

    def _parse_message_item(
        self, item: Dict[str, Any], thread_name: str, participants: List[str]
    ) -> Optional[FacebookMessage]:
        """Parse a single message item from JSON."""
        content = item.get("content", "")
        if not content:
            return None

        # Extract timestamp
        timestamp = None
        if "timestamp_ms" in item:
            try:
                timestamp = datetime.fromtimestamp(item["timestamp_ms"] / 1000)
            except (ValueError, TypeError):
                pass

        sender = item.get("sender_name", "Unknown")
        msg_id = f"msg_{hash(content)}_{item.get('timestamp_ms', 0)}"

        return FacebookMessage(
            id=msg_id,
            timestamp=timestamp,
            sender=sender,
            content=content,
            thread_name=thread_name,
            participants=participants,
            metadata={"raw": item},
        )

    def extract_and_parse(
        self, output_dir: Optional[Path] = None
    ) -> Tuple[List[FacebookPost], List[FacebookMessage]]:
        """Extract archive and parse all content.

        Args:
            output_dir: Directory to extract to

        Returns:
            Tuple of (posts, messages)
        """
        data_dir = self.extract(output_dir)
        posts = self.parse_posts(data_dir)
        messages = self.parse_messages(data_dir)
        return posts, messages
