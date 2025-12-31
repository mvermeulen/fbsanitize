"""Content sanitization and backup functionality."""

import json
import logging
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from fbsanitize.config import Config
from fbsanitize.models import (
    AnalysisReport,
    FacebookMessage,
    FacebookPost,
    SanitizationAction,
    SanitizationSuggestion,
)

logger = logging.getLogger(__name__)


class SanitizerError(Exception):
    """Error during sanitization."""

    pass


class FacebookSanitizer:
    """Sanitize Facebook content based on AI suggestions."""

    def __init__(self, config: Config):
        """Initialize sanitizer with configuration.

        Args:
            config: Application configuration
        """
        self.config = config

    def create_backup(self, archive_path: Path) -> Path:
        """Create a backup of the original archive.

        Args:
            archive_path: Path to the archive to backup

        Returns:
            Path to the backup file
        """
        if not self.config.sanitization.backup_enabled:
            logger.info("Backups disabled, skipping")
            return archive_path

        backup_dir = Path(self.config.sanitization.backup_dir)
        backup_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{archive_path.stem}_backup_{timestamp}{archive_path.suffix}"
        backup_path = backup_dir / backup_name

        try:
            shutil.copy2(archive_path, backup_path)
            logger.info(f"Created backup: {backup_path}")
            return backup_path
        except Exception as e:
            raise SanitizerError(f"Backup failed: {e}")

    def sanitize_content(
        self,
        content: str,
        suggestions: List[SanitizationSuggestion],
    ) -> str:
        """Apply sanitization suggestions to content.

        Args:
            content: Original content text
            suggestions: List of suggestions for this content

        Returns:
            Sanitized content
        """
        sanitized = content

        for suggestion in suggestions:
            if suggestion.suggested_action == SanitizationAction.REMOVE:
                # Remove the entire content
                return "[CONTENT REMOVED]"

            elif suggestion.suggested_action == SanitizationAction.REDACT:
                # Replace snippet with alternative text or [REDACTED]
                if suggestion.snippet in sanitized:
                    replacement = suggestion.alternative_text or "[REDACTED]"
                    sanitized = sanitized.replace(suggestion.snippet, replacement)

            elif suggestion.suggested_action == SanitizationAction.ANONYMIZE:
                # Replace with anonymized version
                if suggestion.snippet in sanitized and suggestion.alternative_text:
                    sanitized = sanitized.replace(
                        suggestion.snippet, suggestion.alternative_text
                    )

        return sanitized

    def sanitize_posts(
        self,
        posts: List[FacebookPost],
        suggestions: List[SanitizationSuggestion],
    ) -> List[FacebookPost]:
        """Sanitize posts based on suggestions.

        Args:
            posts: List of original posts
            suggestions: All sanitization suggestions

        Returns:
            List of sanitized posts
        """
        # Group suggestions by content ID
        suggestions_by_id: Dict[str, List[SanitizationSuggestion]] = {}
        for suggestion in suggestions:
            if suggestion.content_id not in suggestions_by_id:
                suggestions_by_id[suggestion.content_id] = []
            suggestions_by_id[suggestion.content_id].append(suggestion)

        sanitized_posts = []
        for post in posts:
            post_suggestions = suggestions_by_id.get(post.id, [])

            if post_suggestions:
                # Create a copy and sanitize
                sanitized_content = self.sanitize_content(
                    post.content, post_suggestions
                )

                sanitized_post = post.model_copy(deep=True)
                sanitized_post.content = sanitized_content
                sanitized_posts.append(sanitized_post)
            else:
                # No changes needed
                sanitized_posts.append(post)

        return sanitized_posts

    def sanitize_messages(
        self,
        messages: List[FacebookMessage],
        suggestions: List[SanitizationSuggestion],
    ) -> List[FacebookMessage]:
        """Sanitize messages based on suggestions.

        Args:
            messages: List of original messages
            suggestions: All sanitization suggestions

        Returns:
            List of sanitized messages
        """
        # Group suggestions by content ID
        suggestions_by_id: Dict[str, List[SanitizationSuggestion]] = {}
        for suggestion in suggestions:
            if suggestion.content_id not in suggestions_by_id:
                suggestions_by_id[suggestion.content_id] = []
            suggestions_by_id[suggestion.content_id].append(suggestion)

        sanitized_messages = []
        for message in messages:
            msg_suggestions = suggestions_by_id.get(message.id, [])

            if msg_suggestions:
                # Create a copy and sanitize
                sanitized_content = self.sanitize_content(
                    message.content, msg_suggestions
                )

                sanitized_message = message.model_copy(deep=True)
                sanitized_message.content = sanitized_content
                sanitized_messages.append(sanitized_message)
            else:
                # No changes needed
                sanitized_messages.append(message)

        return sanitized_messages

    def generate_change_log(
        self,
        report: AnalysisReport,
        output_path: Optional[Path] = None,
    ) -> Dict:
        """Generate a detailed change log.

        Args:
            report: Analysis report with suggestions
            output_path: Optional path to save the log

        Returns:
            Change log dictionary
        """
        change_log = {
            "timestamp": datetime.now().isoformat(),
            "archive": report.archive_path,
            "total_changes": len(report.suggestions),
            "changes_by_action": {},
            "changes_by_severity": {},
            "changes_by_category": {},
            "detailed_changes": [],
        }

        # Count by action, severity, category
        for suggestion in report.suggestions:
            action = suggestion.suggested_action
            severity = suggestion.severity
            category = suggestion.risk_category

            change_log["changes_by_action"][action] = (
                change_log["changes_by_action"].get(action, 0) + 1
            )
            change_log["changes_by_severity"][severity] = (
                change_log["changes_by_severity"].get(severity, 0) + 1
            )
            change_log["changes_by_category"][category] = (
                change_log["changes_by_category"].get(category, 0) + 1
            )

            # Add detailed change
            change_log["detailed_changes"].append(
                {
                    "content_id": suggestion.content_id,
                    "content_type": suggestion.content_type,
                    "action": suggestion.suggested_action,
                    "category": suggestion.risk_category,
                    "severity": suggestion.severity,
                    "reasoning": suggestion.reasoning,
                    "snippet": suggestion.snippet,
                }
            )

        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w") as f:
                json.dump(change_log, f, indent=2, default=str)
            logger.info(f"Change log saved to {output_path}")

        return change_log

    def preview_sanitization(
        self,
        posts: List[FacebookPost],
        messages: List[FacebookMessage],
        report: AnalysisReport,
    ) -> Dict:
        """Preview what would be changed without modifying data.

        Args:
            posts: Original posts
            messages: Original messages
            report: Analysis report

        Returns:
            Preview dictionary with before/after examples
        """
        preview = {
            "total_items": len(posts) + len(messages),
            "items_to_change": len(set(s.content_id for s in report.suggestions)),
            "summary": report.get_summary_stats(),
            "examples": [],
        }

        # Show up to 5 examples of changes
        suggestions_by_id = {}
        for suggestion in report.suggestions:
            if suggestion.content_id not in suggestions_by_id:
                suggestions_by_id[suggestion.content_id] = []
            suggestions_by_id[suggestion.content_id].append(suggestion)

        example_count = 0
        max_examples = 5

        # Get examples from posts
        for post in posts:
            if example_count >= max_examples:
                break

            if post.id in suggestions_by_id:
                post_suggestions = suggestions_by_id[post.id]
                sanitized = self.sanitize_content(post.content, post_suggestions)

                preview["examples"].append(
                    {
                        "type": "post",
                        "id": post.id,
                        "before": post.content,
                        "after": sanitized,
                        "suggestions": [
                            {
                                "action": s.suggested_action,
                                "category": s.risk_category,
                                "reasoning": s.reasoning,
                            }
                            for s in post_suggestions
                        ],
                    }
                )
                example_count += 1

        # Get examples from messages if needed
        for message in messages:
            if example_count >= max_examples:
                break

            if message.id in suggestions_by_id:
                msg_suggestions = suggestions_by_id[message.id]
                sanitized = self.sanitize_content(message.content, msg_suggestions)

                preview["examples"].append(
                    {
                        "type": "message",
                        "id": message.id,
                        "before": message.content,
                        "after": sanitized,
                        "suggestions": [
                            {
                                "action": s.suggested_action,
                                "category": s.risk_category,
                                "reasoning": s.reasoning,
                            }
                            for s in msg_suggestions
                        ],
                    }
                )
                example_count += 1

        return preview
