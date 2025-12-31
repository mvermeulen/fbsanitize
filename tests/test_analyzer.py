"""Tests for Ollama analyzer."""

import json
from unittest.mock import MagicMock, patch

import pytest

from fbsanitize.analyzer import AnalyzerError, FacebookAnalyzer
from fbsanitize.models import ContentType, RiskCategory, SensitivityLevel


def test_analyzer_init(sample_config):
    """Test initializing analyzer."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)
        assert analyzer.config == sample_config


def test_build_analysis_prompt(sample_config):
    """Test building analysis prompt."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        prompt = analyzer._build_analysis_prompt("Test content", "post")

        assert "Test content" in prompt
        assert "post" in prompt
        assert "personal_info" in prompt
        assert "JSON" in prompt


def test_analyze_content_success(sample_config, mock_ollama_response):
    """Test successful content analysis."""
    with patch("fbsanitize.analyzer.ollama.Client") as mock_client:
        mock_instance = MagicMock()
        mock_instance.generate.return_value = mock_ollama_response
        mock_client.return_value = mock_instance

        analyzer = FacebookAnalyzer(sample_config)
        suggestions = analyzer.analyze_content(
            "Test content with personal info",
            "test_1",
            ContentType.POST,
        )

        assert len(suggestions) == 1
        assert suggestions[0].content_id == "test_1"
        assert suggestions[0].risk_category == RiskCategory.PERSONAL_INFO


def test_analyze_content_empty_content(sample_config):
    """Test analyzing empty content."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        suggestions = analyzer.analyze_content("", "test_1", ContentType.POST)

        assert suggestions == []


def test_analyze_content_whitespace_only(sample_config):
    """Test analyzing whitespace-only content."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        suggestions = analyzer.analyze_content("   \n\t  ", "test_1", ContentType.POST)

        assert suggestions == []


def test_parse_ollama_response_valid_json(sample_config):
    """Test parsing valid Ollama JSON response."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        response_text = json.dumps([
            {
                "risk_category": "personal_info",
                "severity": "high",
                "confidence": 0.9,
                "reasoning": "Test",
                "suggested_action": "redact",
                "snippet": "test",
                "alternative_text": "REDACTED",
            }
        ])

        findings = analyzer._parse_ollama_response(response_text)

        assert len(findings) == 1
        assert findings[0]["risk_category"] == "personal_info"


def test_parse_ollama_response_with_extra_text(sample_config):
    """Test parsing response with extra text around JSON."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        response_text = 'Here is the analysis:\n[{"risk_category": "personal_info", "severity": "high", "confidence": 0.9, "reasoning": "Test", "suggested_action": "redact", "snippet": "test"}]\nEnd of analysis.'

        findings = analyzer._parse_ollama_response(response_text)

        assert len(findings) == 1


def test_parse_ollama_response_empty_array(sample_config):
    """Test parsing empty array response."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        findings = analyzer._parse_ollama_response("[]")

        assert findings == []


def test_parse_ollama_response_invalid_json(sample_config):
    """Test parsing invalid JSON response."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        findings = analyzer._parse_ollama_response("invalid json{{{")

        assert findings == []


def test_parse_ollama_response_no_json(sample_config):
    """Test parsing response with no JSON array."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        findings = analyzer._parse_ollama_response("Just plain text")

        assert findings == []


def test_create_suggestion(sample_config):
    """Test creating suggestion from finding."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        finding = {
            "risk_category": "personal_info",
            "severity": "high",
            "confidence": 0.95,
            "reasoning": "Contains PII",
            "suggested_action": "redact",
            "snippet": "SSN: 123-45-6789",
            "alternative_text": "[REDACTED]",
        }

        suggestion = analyzer._create_suggestion("test_1", ContentType.POST, finding)

        assert suggestion.content_id == "test_1"
        assert suggestion.content_type == ContentType.POST
        assert suggestion.risk_category == RiskCategory.PERSONAL_INFO
        assert suggestion.severity == SensitivityLevel.HIGH
        assert suggestion.confidence == 0.95


def test_create_suggestion_invalid_enum_values(sample_config):
    """Test creating suggestion with invalid enum values falls back to defaults."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        finding = {
            "risk_category": "invalid_category",
            "severity": "invalid_severity",
            "confidence": 0.5,
            "reasoning": "Test",
            "suggested_action": "invalid_action",
            "snippet": "test",
        }

        suggestion = analyzer._create_suggestion("test_1", ContentType.POST, finding)

        assert suggestion.risk_category == RiskCategory.OTHER
        assert suggestion.severity == SensitivityLevel.MEDIUM
        assert suggestion.suggested_action == "keep"  # Enum is already converted to string


def test_analyze_posts(sample_config, sample_posts, mock_ollama_response):
    """Test analyzing multiple posts."""
    with patch("fbsanitize.analyzer.ollama.Client") as mock_client:
        mock_instance = MagicMock()
        mock_instance.generate.return_value = mock_ollama_response
        mock_client.return_value = mock_instance

        analyzer = FacebookAnalyzer(sample_config)
        suggestions = analyzer.analyze_posts(sample_posts)

        # Should analyze all 3 posts
        assert mock_instance.generate.call_count == 3
        assert len(suggestions) == 3


def test_analyze_posts_with_max_items(sample_config, sample_posts, mock_ollama_response):
    """Test analyzing posts with max_items limit."""
    with patch("fbsanitize.analyzer.ollama.Client") as mock_client:
        mock_instance = MagicMock()
        mock_instance.generate.return_value = mock_ollama_response
        mock_client.return_value = mock_instance

        sample_config.analysis.max_items = 2
        analyzer = FacebookAnalyzer(sample_config)
        suggestions = analyzer.analyze_posts(sample_posts)

        # Should only analyze 2 posts
        assert mock_instance.generate.call_count == 2


def test_analyze_messages(sample_config, sample_messages, mock_ollama_response):
    """Test analyzing multiple messages."""
    with patch("fbsanitize.analyzer.ollama.Client") as mock_client:
        mock_instance = MagicMock()
        mock_instance.generate.return_value = mock_ollama_response
        mock_client.return_value = mock_instance

        analyzer = FacebookAnalyzer(sample_config)
        suggestions = analyzer.analyze_messages(sample_messages)

        assert mock_instance.generate.call_count == 2
        assert len(suggestions) == 2


def test_analyze_content_ollama_error(sample_config):
    """Test handling Ollama errors."""
    with patch("fbsanitize.analyzer.ollama.Client") as mock_client:
        mock_instance = MagicMock()
        mock_instance.generate.side_effect = Exception("Ollama connection failed")
        mock_client.return_value = mock_instance

        analyzer = FacebookAnalyzer(sample_config)

        with pytest.raises(AnalyzerError, match="Analysis failed"):
            analyzer.analyze_content("Test content", "test_1", ContentType.POST)


def test_create_report(sample_config, sample_posts, sample_messages, sample_suggestions):
    """Test creating analysis report."""
    with patch("fbsanitize.analyzer.ollama.Client"):
        analyzer = FacebookAnalyzer(sample_config)

        report = analyzer.create_report(
            "/path/to/archive.zip",
            sample_posts,
            sample_messages,
            sample_suggestions,
        )

        assert report.archive_path == "/path/to/archive.zip"
        assert report.total_items_analyzed == 5  # 3 posts + 2 messages
        assert len(report.suggestions) == 3
        assert report.model_used == sample_config.ollama.model
        assert "posts_analyzed" in report.metadata
        assert report.metadata["posts_analyzed"] == 3
