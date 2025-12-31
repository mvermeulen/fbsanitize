"""Tests for CLI interface."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from fbsanitize.cli import main


@pytest.fixture
def cli_runner():
    """Create a CLI runner."""
    return CliRunner()


def test_cli_version(cli_runner):
    """Test CLI version command."""
    result = cli_runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_cli_help(cli_runner):
    """Test CLI help command."""
    result = cli_runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "Facebook Content Sanitizer" in result.output


def test_analyze_command_help(cli_runner):
    """Test analyze command help."""
    result = cli_runner.invoke(main, ["analyze", "--help"])
    assert result.exit_code == 0
    assert "Analyze a Facebook archive" in result.output


def test_sanitize_command_help(cli_runner):
    """Test sanitize command help."""
    result = cli_runner.invoke(main, ["sanitize", "--help"])
    assert result.exit_code == 0
    assert "Sanitize Facebook content" in result.output


def test_report_command_help(cli_runner):
    """Test report command help."""
    result = cli_runner.invoke(main, ["report", "--help"])
    assert result.exit_code == 0
    assert "Generate a detailed report" in result.output


@patch("fbsanitize.cli.FacebookDataExtractor")
@patch("fbsanitize.cli.FacebookAnalyzer")
def test_analyze_command(mock_analyzer_class, mock_extractor_class, cli_runner, sample_zip_archive, temp_dir):
    """Test analyze command execution."""
    # Mock extractor
    mock_extractor = MagicMock()
    mock_extractor.extract_and_parse.return_value = ([], [])
    mock_extractor_class.return_value = mock_extractor

    # Mock analyzer
    mock_analyzer = MagicMock()
    mock_analyzer.analyze_posts.return_value = []
    mock_analyzer.analyze_messages.return_value = []
    mock_report = MagicMock()
    mock_report.model_dump.return_value = {"test": "data"}
    mock_report.get_summary_stats.return_value = {
        "total_suggestions": 0,
        "by_severity": {},
        "by_category": {},
    }
    mock_report.total_items_analyzed = 0
    mock_analyzer.create_report.return_value = mock_report
    mock_analyzer_class.return_value = mock_analyzer

    output_file = temp_dir / "report.json"

    result = cli_runner.invoke(
        main,
        ["analyze", str(sample_zip_archive), "--output", str(output_file)],
    )

    assert result.exit_code == 0
    assert output_file.exists()


@patch("fbsanitize.cli.FacebookDataExtractor")
@patch("fbsanitize.cli.FacebookAnalyzer")
@patch("fbsanitize.cli.FacebookSanitizer")
def test_sanitize_command_dry_run(
    mock_sanitizer_class,
    mock_analyzer_class,
    mock_extractor_class,
    cli_runner,
    sample_zip_archive,
    temp_dir,
):
    """Test sanitize command with dry-run."""
    # Mock extractor
    mock_extractor = MagicMock()
    mock_extractor.extract_and_parse.return_value = ([], [])
    mock_extractor_class.return_value = mock_extractor

    # Mock analyzer
    mock_analyzer = MagicMock()
    mock_analyzer.analyze_posts.return_value = []
    mock_analyzer.analyze_messages.return_value = []
    mock_report = MagicMock()
    mock_analyzer.create_report.return_value = mock_report
    mock_analyzer_class.return_value = mock_analyzer

    # Mock sanitizer
    mock_sanitizer = MagicMock()
    mock_sanitizer.preview_sanitization.return_value = {
        "total_items": 0,
        "items_to_change": 0,
        "summary": {},
        "examples": [],
    }
    mock_sanitizer_class.return_value = mock_sanitizer

    output_file = temp_dir / "preview.json"

    result = cli_runner.invoke(
        main,
        [
            "sanitize",
            str(sample_zip_archive),
            "--dry-run",
            "--output",
            str(output_file),
        ],
    )

    assert result.exit_code == 0
    assert mock_sanitizer.preview_sanitization.called


@patch("fbsanitize.cli.FacebookDataExtractor")
@patch("fbsanitize.cli.FacebookAnalyzer")
@patch("fbsanitize.cli.FacebookSanitizer")
def test_sanitize_command_with_backup(
    mock_sanitizer_class,
    mock_analyzer_class,
    mock_extractor_class,
    cli_runner,
    sample_zip_archive,
    temp_dir,
):
    """Test sanitize command creates backup."""
    # Mock extractor
    mock_extractor = MagicMock()
    mock_extractor.extract_and_parse.return_value = ([], [])
    mock_extractor_class.return_value = mock_extractor

    # Mock analyzer
    mock_analyzer = MagicMock()
    mock_analyzer.analyze_posts.return_value = []
    mock_analyzer.analyze_messages.return_value = []
    mock_report = MagicMock()
    mock_analyzer.create_report.return_value = mock_report
    mock_analyzer_class.return_value = mock_analyzer

    # Mock sanitizer
    mock_sanitizer = MagicMock()
    mock_sanitizer.create_backup.return_value = temp_dir / "backup.zip"
    mock_sanitizer.sanitize_posts.return_value = []
    mock_sanitizer.sanitize_messages.return_value = []
    mock_sanitizer_class.return_value = mock_sanitizer

    result = cli_runner.invoke(main, ["sanitize", str(sample_zip_archive)])

    assert result.exit_code == 0
    assert mock_sanitizer.create_backup.called


def test_report_command_json(cli_runner, temp_dir):
    """Test report command with JSON format."""
    # Create a sample report file
    report_file = temp_dir / "report.json"
    report_data = {
        "archive_path": "/test/archive.zip",
        "analysis_timestamp": "2024-01-01T00:00:00",
        "model_used": "llama3:8b",
        "total_items_analyzed": 10,
        "suggestions": [],
    }

    import json

    with open(report_file, "w") as f:
        json.dump(report_data, f)

    result = cli_runner.invoke(main, ["report", str(report_file), "--format", "json"])

    assert result.exit_code == 0
    assert "llama3:8b" in result.output


def test_report_command_text(cli_runner, temp_dir):
    """Test report command with text format."""
    # Create a sample report file
    report_file = temp_dir / "report.json"
    report_data = {
        "archive_path": "/test/archive.zip",
        "analysis_timestamp": "2024-01-01T00:00:00",
        "model_used": "llama3:8b",
        "total_items_analyzed": 10,
        "suggestions": [],
    }

    import json

    with open(report_file, "w") as f:
        json.dump(report_data, f)

    result = cli_runner.invoke(main, ["report", str(report_file), "--format", "text"])

    assert result.exit_code == 0
    assert "Facebook Content Analysis Report" in result.output


def test_report_command_html(cli_runner, temp_dir):
    """Test report command with HTML format."""
    # Create a sample report file
    report_file = temp_dir / "report.json"
    report_data = {
        "archive_path": "/test/archive.zip",
        "analysis_timestamp": "2024-01-01T00:00:00",
        "model_used": "llama3:8b",
        "total_items_analyzed": 10,
        "suggestions": [],
    }

    import json

    with open(report_file, "w") as f:
        json.dump(report_data, f)

    output_file = temp_dir / "report.html"

    result = cli_runner.invoke(
        main,
        ["report", str(report_file), "--format", "html", "--output", str(output_file)],
    )

    assert result.exit_code == 0
    assert output_file.exists()

    html_content = output_file.read_text()
    assert "<!DOCTYPE html>" in html_content
    assert "llama3:8b" in html_content


def test_analyze_command_missing_archive(cli_runner):
    """Test analyze command with missing archive."""
    result = cli_runner.invoke(main, ["analyze", "/nonexistent/archive.zip"])

    assert result.exit_code != 0


def test_report_command_missing_file(cli_runner):
    """Test report command with missing file."""
    result = cli_runner.invoke(main, ["report", "/nonexistent/report.json"])

    assert result.exit_code != 0
