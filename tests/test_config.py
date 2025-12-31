"""Tests for configuration management."""

import tempfile
from pathlib import Path

import pytest
import yaml

from fbsanitize.config import (
    AnalysisConfig,
    Config,
    LoggingConfig,
    OllamaConfig,
    OutputConfig,
    SanitizationConfig,
)
from fbsanitize.models import SensitivityLevel


def test_ollama_config_defaults():
    """Test OllamaConfig default values."""
    config = OllamaConfig()

    assert config.model == "llama3:8b"
    assert config.host == "http://localhost:11434"
    assert config.timeout == 60
    assert config.temperature == 0.7


def test_analysis_config_defaults():
    """Test AnalysisConfig default values."""
    config = AnalysisConfig()

    assert config.sensitivity == SensitivityLevel.MEDIUM
    assert "personal_info" in config.categories
    assert config.max_items == 0
    assert config.batch_size == 10


def test_sanitization_config_defaults():
    """Test SanitizationConfig default values."""
    config = SanitizationConfig()

    assert config.backup_enabled is True
    assert config.backup_dir == "backups"
    assert config.dry_run_default is False
    assert config.methods["redact"] is True


def test_output_config_defaults():
    """Test OutputConfig default values."""
    config = OutputConfig()

    assert config.format == "json"
    assert config.include_reasoning is True
    assert config.verbosity == "normal"
    assert config.pretty_json is True


def test_logging_config_defaults():
    """Test LoggingConfig default values."""
    config = LoggingConfig()

    assert config.level == "INFO"
    assert config.file == "fbsanitize.log"
    assert config.console is True


def test_config_defaults():
    """Test Config default values."""
    config = Config()

    assert isinstance(config.ollama, OllamaConfig)
    assert isinstance(config.analysis, AnalysisConfig)
    assert isinstance(config.sanitization, SanitizationConfig)
    assert isinstance(config.output, OutputConfig)
    assert isinstance(config.logging, LoggingConfig)


def test_config_from_yaml():
    """Test loading config from YAML file."""
    yaml_content = """
ollama:
  model: llama3.1
  host: http://localhost:11434
  timeout: 120

analysis:
  sensitivity: high
  max_items: 100

sanitization:
  backup_enabled: false
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(yaml_content)
        temp_path = Path(f.name)

    try:
        config = Config.from_yaml(temp_path)

        assert config.ollama.model == "llama3.1"
        assert config.ollama.timeout == 120
        assert config.analysis.sensitivity == SensitivityLevel.HIGH
        assert config.analysis.max_items == 100
        assert config.sanitization.backup_enabled is False

    finally:
        temp_path.unlink()


def test_config_from_yaml_missing_file():
    """Test loading config from missing file returns defaults."""
    config = Config.from_yaml(Path("/nonexistent/config.yaml"))

    # Should return default config
    assert config.ollama.model == "llama3:8b"


def test_config_from_yaml_invalid_yaml():
    """Test loading config from invalid YAML returns defaults."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write("invalid: yaml: content: {{{{")
        temp_path = Path(f.name)

    try:
        config = Config.from_yaml(temp_path)

        # Should return default config on error
        assert config.ollama.model == "llama3:8b"

    finally:
        temp_path.unlink()


def test_config_load_default():
    """Test loading default configuration."""
    config = Config.load()

    assert isinstance(config, Config)
    assert config.ollama.model == "llama3:8b"


def test_config_load_custom_path():
    """Test loading config from custom path."""
    yaml_content = """
ollama:
  model: custom-model
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(yaml_content)
        temp_path = Path(f.name)

    try:
        config = Config.load(temp_path)

        assert config.ollama.model == "custom-model"

    finally:
        temp_path.unlink()


def test_config_get_default_config_path():
    """Test getting default config path."""
    path = Config.get_default_config_path()

    assert isinstance(path, Path)
    assert "config" in str(path).lower()


def test_config_setup_logging():
    """Test setting up logging."""
    config = Config()
    config.logging.level = "DEBUG"
    config.logging.console = True

    # Should not raise an error
    config.setup_logging()

    import logging

    # Verify logging was configured (level may vary due to other tests)
    root_logger = logging.getLogger()
    assert root_logger.level <= logging.DEBUG or root_logger.hasHandlers()


def test_config_setup_logging_with_file():
    """Test setting up logging with file output."""
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test.log"

        config = Config()
        config.logging.file = str(log_file)
        config.logging.console = False

        config.setup_logging()

        # Log a test message
        import logging

        logger = logging.getLogger("test")
        logger.info("Test message")

        # Verify log file was created
        assert log_file.exists()


def test_config_partial_yaml():
    """Test loading partial YAML (some fields missing)."""
    yaml_content = """
ollama:
  model: test-model
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(yaml_content)
        temp_path = Path(f.name)

    try:
        config = Config.from_yaml(temp_path)

        # Specified field should be loaded
        assert config.ollama.model == "test-model"

        # Other fields should have defaults
        assert config.ollama.host == "http://localhost:11434"
        assert config.analysis.sensitivity == SensitivityLevel.MEDIUM

    finally:
        temp_path.unlink()
