"""Ollama integration for content analysis."""

import json
import logging
from typing import List, Optional

import ollama

from fbsanitize.config import Config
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

logger = logging.getLogger(__name__)


class AnalyzerError(Exception):
    """Error during content analysis."""

    pass


class FacebookAnalyzer:
    """Analyze Facebook content using Ollama AI."""

    def __init__(self, config: Config):
        """Initialize analyzer with configuration.

        Args:
            config: Application configuration
        """
        self.config = config
        self.client = ollama.Client(host=config.ollama.host)

    def _build_analysis_prompt(self, content: str, content_type: str) -> str:
        """Build the prompt for Ollama analysis.

        Args:
            content: Content to analyze
            content_type: Type of content (post, message, etc.)

        Returns:
            Formatted prompt string
        """
        categories_str = ", ".join(self.config.analysis.categories)

        prompt = f"""You are a privacy and content analysis assistant. Analyze the following Facebook {content_type} for sensitive or potentially problematic content.

Content to analyze:
---
{content}
---

Analyze this content for the following categories:
{categories_str}

For each issue found, provide:
1. The risk category (one of: {categories_str})
2. Severity level (low, medium, or high)
3. Confidence score (0.0 to 1.0)
4. Brief reasoning (1-2 sentences)
5. Suggested action (redact, remove, anonymize, or keep)
6. A short snippet showing the problematic part
7. Alternative text if applicable (for redact/anonymize actions)

Respond ONLY with a JSON array of findings. Each finding should be an object with these fields:
- risk_category: string
- severity: string (low/medium/high)
- confidence: number (0.0-1.0)
- reasoning: string
- suggested_action: string (redact/remove/anonymize/keep)
- snippet: string
- alternative_text: string or null

If no issues are found, return an empty array: []

Example response:
[
  {{
    "risk_category": "personal_info",
    "severity": "high",
    "confidence": 0.95,
    "reasoning": "Contains a phone number that could be used to contact or identify the user.",
    "suggested_action": "redact",
    "snippet": "Call me at 555-1234",
    "alternative_text": "Call me at [REDACTED]"
  }}
]

Remember: Respond ONLY with valid JSON, no additional text."""

        return prompt

    def analyze_content(
        self, content: str, content_id: str, content_type: ContentType
    ) -> List[SanitizationSuggestion]:
        """Analyze a single piece of content.

        Args:
            content: Content text to analyze
            content_id: Unique identifier for the content
            content_type: Type of content

        Returns:
            List of sanitization suggestions
        """
        if not content or not content.strip():
            return []

        try:
            prompt = self._build_analysis_prompt(content, content_type.value)

            response = self.client.generate(
                model=self.config.ollama.model,
                prompt=prompt,
                options={
                    "temperature": self.config.ollama.temperature,
                },
            )

            response_text = response.get("response", "").strip()

            # Parse JSON response
            findings = self._parse_ollama_response(response_text)

            # Convert to SanitizationSuggestion objects
            suggestions = []
            for finding in findings:
                try:
                    suggestion = self._create_suggestion(
                        content_id, content_type, finding
                    )
                    suggestions.append(suggestion)
                except Exception as e:
                    logger.warning(f"Error creating suggestion: {e}")

            return suggestions

        except Exception as e:
            logger.error(f"Error analyzing content {content_id}: {e}")
            raise AnalyzerError(f"Analysis failed: {e}")

    def _parse_ollama_response(self, response_text: str) -> List[dict]:
        """Parse Ollama JSON response.

        Args:
            response_text: Raw response from Ollama

        Returns:
            List of finding dictionaries
        """
        try:
            # Try to extract JSON from response
            # Sometimes the model adds extra text, so find the JSON array
            start_idx = response_text.find("[")
            end_idx = response_text.rfind("]") + 1

            if start_idx == -1 or end_idx == 0:
                logger.warning("No JSON array found in response")
                return []

            json_str = response_text[start_idx:end_idx]
            findings = json.loads(json_str)

            if not isinstance(findings, list):
                logger.warning("Response is not a JSON array")
                return []

            return findings

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in Ollama response: {e}")
            logger.debug(f"Response text: {response_text}")
            return []

    def _create_suggestion(
        self, content_id: str, content_type: ContentType, finding: dict
    ) -> SanitizationSuggestion:
        """Create a SanitizationSuggestion from a finding dictionary.

        Args:
            content_id: Content identifier
            content_type: Type of content
            finding: Finding dictionary from Ollama

        Returns:
            SanitizationSuggestion object
        """
        # Map string values to enums
        risk_category_str = finding.get("risk_category", "other")
        try:
            risk_category = RiskCategory(risk_category_str)
        except ValueError:
            risk_category = RiskCategory.OTHER

        severity_str = finding.get("severity", "medium")
        try:
            severity = SensitivityLevel(severity_str)
        except ValueError:
            severity = SensitivityLevel.MEDIUM

        action_str = finding.get("suggested_action", "keep")
        try:
            action = SanitizationAction(action_str)
        except ValueError:
            action = SanitizationAction.KEEP

        return SanitizationSuggestion(
            content_id=content_id,
            content_type=content_type,
            risk_category=risk_category,
            severity=severity,
            confidence=float(finding.get("confidence", 0.5)),
            reasoning=finding.get("reasoning", "No reasoning provided"),
            suggested_action=action,
            snippet=finding.get("snippet", ""),
            alternative_text=finding.get("alternative_text"),
        )

    def analyze_posts(self, posts: List[FacebookPost]) -> List[SanitizationSuggestion]:
        """Analyze multiple posts.

        Args:
            posts: List of FacebookPost objects

        Returns:
            List of all suggestions
        """
        all_suggestions = []

        max_items = self.config.analysis.max_items
        posts_to_analyze = posts[:max_items] if max_items > 0 else posts

        logger.info(f"Analyzing {len(posts_to_analyze)} posts")

        for i, post in enumerate(posts_to_analyze, 1):
            if i % 10 == 0:
                logger.info(f"Analyzed {i}/{len(posts_to_analyze)} posts")

            try:
                suggestions = self.analyze_content(
                    post.content, post.id, ContentType.POST
                )
                all_suggestions.extend(suggestions)
            except Exception as e:
                logger.warning(f"Error analyzing post {post.id}: {e}")

        return all_suggestions

    def analyze_messages(
        self, messages: List[FacebookMessage]
    ) -> List[SanitizationSuggestion]:
        """Analyze multiple messages.

        Args:
            messages: List of FacebookMessage objects

        Returns:
            List of all suggestions
        """
        all_suggestions = []

        max_items = self.config.analysis.max_items
        messages_to_analyze = messages[:max_items] if max_items > 0 else messages

        logger.info(f"Analyzing {len(messages_to_analyze)} messages")

        for i, message in enumerate(messages_to_analyze, 1):
            if i % 10 == 0:
                logger.info(f"Analyzed {i}/{len(messages_to_analyze)} messages")

            try:
                suggestions = self.analyze_content(
                    message.content, message.id, ContentType.MESSAGE
                )
                all_suggestions.extend(suggestions)
            except Exception as e:
                logger.warning(f"Error analyzing message {message.id}: {e}")

        return all_suggestions

    def create_report(
        self,
        archive_path: str,
        posts: List[FacebookPost],
        messages: List[FacebookMessage],
        suggestions: List[SanitizationSuggestion],
    ) -> AnalysisReport:
        """Create an analysis report.

        Args:
            archive_path: Path to the analyzed archive
            posts: List of posts analyzed
            messages: List of messages analyzed
            suggestions: All suggestions generated

        Returns:
            AnalysisReport object
        """
        total_items = len(posts) + len(messages)

        report = AnalysisReport(
            archive_path=archive_path,
            model_used=self.config.ollama.model,
            total_items_analyzed=total_items,
            suggestions=suggestions,
        )

        # Generate summary statistics
        report.summary = report.get_summary_stats()
        report.metadata = {
            "posts_analyzed": len(posts),
            "messages_analyzed": len(messages),
            "config": {
                "model": self.config.ollama.model,
                "sensitivity": self.config.analysis.sensitivity,
                "categories": self.config.analysis.categories,
            },
        }

        return report
