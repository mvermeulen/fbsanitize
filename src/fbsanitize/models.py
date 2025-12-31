"""Data models for Facebook content and analysis results."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ContentType(str, Enum):
    """Type of Facebook content."""

    POST = "post"
    COMMENT = "comment"
    MESSAGE = "message"
    PROFILE = "profile"
    PHOTO = "photo"
    VIDEO = "video"


class SensitivityLevel(str, Enum):
    """Sensitivity level for content analysis."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RiskCategory(str, Enum):
    """Categories of privacy/sensitivity risks."""

    PERSONAL_INFO = "personal_info"
    CONTROVERSIAL_OPINIONS = "controversial_opinions"
    OUTDATED_VIEWS = "outdated_views"
    EMBARRASSING_CONTENT = "embarrassing_content"
    LOCATION_DATA = "location_data"
    FINANCIAL_INFO = "financial_info"
    OTHER = "other"


class SanitizationAction(str, Enum):
    """Actions that can be taken to sanitize content."""

    REDACT = "redact"
    REMOVE = "remove"
    ANONYMIZE = "anonymize"
    KEEP = "keep"


class FacebookPost(BaseModel):
    """Model for a Facebook post."""

    id: str = Field(description="Unique identifier for the post")
    timestamp: Optional[datetime] = Field(None, description="When the post was created")
    content: str = Field(description="Text content of the post")
    content_type: ContentType = Field(default=ContentType.POST)
    attachments: List[str] = Field(default_factory=list, description="Attached media")
    reactions: Dict[str, int] = Field(
        default_factory=dict, description="Reaction counts"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    class Config:
        """Pydantic config."""

        use_enum_values = True


class FacebookMessage(BaseModel):
    """Model for a Facebook message."""

    id: str = Field(description="Unique identifier for the message")
    timestamp: Optional[datetime] = Field(
        None, description="When the message was sent"
    )
    sender: str = Field(description="Message sender name")
    content: str = Field(description="Message text content")
    thread_name: Optional[str] = Field(None, description="Name of the conversation")
    participants: List[str] = Field(
        default_factory=list, description="Thread participants"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    class Config:
        """Pydantic config."""

        use_enum_values = True


class SanitizationSuggestion(BaseModel):
    """AI-generated suggestion for sanitizing content."""

    content_id: str = Field(description="ID of the content item")
    content_type: ContentType = Field(description="Type of content")
    risk_category: RiskCategory = Field(description="Category of risk identified")
    severity: SensitivityLevel = Field(description="Severity of the risk")
    confidence: float = Field(
        ge=0.0, le=1.0, description="AI confidence in this suggestion (0-1)"
    )
    reasoning: str = Field(description="AI explanation for the suggestion")
    suggested_action: SanitizationAction = Field(
        description="Recommended action to take"
    )
    snippet: str = Field(description="Relevant snippet of the content")
    alternative_text: Optional[str] = Field(
        None, description="Suggested replacement text if applicable"
    )

    class Config:
        """Pydantic config."""

        use_enum_values = True


class AnalysisReport(BaseModel):
    """Complete analysis report for a Facebook archive."""

    archive_path: str = Field(description="Path to the analyzed archive")
    analysis_timestamp: datetime = Field(
        default_factory=datetime.now, description="When analysis was performed"
    )
    model_used: str = Field(description="Ollama model used for analysis")
    total_items_analyzed: int = Field(description="Total number of items analyzed")
    suggestions: List[SanitizationSuggestion] = Field(
        default_factory=list, description="All sanitization suggestions"
    )
    summary: Dict[str, Any] = Field(
        default_factory=dict,
        description="Summary statistics (counts by category, severity, etc.)",
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    class Config:
        """Pydantic config."""

        use_enum_values = True

    def get_high_severity_suggestions(self) -> List[SanitizationSuggestion]:
        """Get only high severity suggestions."""
        return [s for s in self.suggestions if s.severity == SensitivityLevel.HIGH]

    def get_suggestions_by_category(
        self, category: RiskCategory
    ) -> List[SanitizationSuggestion]:
        """Get suggestions for a specific risk category."""
        return [s for s in self.suggestions if s.risk_category == category]

    def get_summary_stats(self) -> Dict[str, Any]:
        """Generate summary statistics."""
        if not self.suggestions:
            return {
                "total_suggestions": 0,
                "by_severity": {},
                "by_category": {},
                "by_action": {},
            }

        by_severity = {}
        by_category = {}
        by_action = {}

        for suggestion in self.suggestions:
            # Count by severity
            severity = suggestion.severity
            by_severity[severity] = by_severity.get(severity, 0) + 1

            # Count by category
            category = suggestion.risk_category
            by_category[category] = by_category.get(category, 0) + 1

            # Count by action
            action = suggestion.suggested_action
            by_action[action] = by_action.get(action, 0) + 1

        return {
            "total_suggestions": len(self.suggestions),
            "by_severity": by_severity,
            "by_category": by_category,
            "by_action": by_action,
            "average_confidence": sum(s.confidence for s in self.suggestions)
            / len(self.suggestions),
        }
