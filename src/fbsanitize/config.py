"""Configuration management for fbsanitize."""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import BaseModel, Field

from fbsanitize.models import SensitivityLevel

logger = logging.getLogger(__name__)


class OllamaConfig(BaseModel):
    """Ollama configuration."""

    model: str = Field(default="llama3:8b", description="Ollama model to use")
    host: str = Field(
        default="http://localhost:11434", description="Ollama server URL"
    )
    timeout: int = Field(default=60, description="Request timeout in seconds")
    temperature: float = Field(
        default=0.7, ge=0.0, le=2.0, description="Model temperature"
    )


class AnalysisConfig(BaseModel):
    """Analysis configuration."""

    sensitivity: SensitivityLevel = Field(
        default=SensitivityLevel.MEDIUM, description="Analysis sensitivity level"
    )
    categories: List[str] = Field(
        default_factory=lambda: [
            "personal_info",
            "controversial_opinions",
            "outdated_views",
            "embarrassing_content",
            "location_data",
            "financial_info",
        ],
        description="Categories to analyze",
    )
    max_items: int = Field(default=0, description="Max items to analyze (0=unlimited)")
    batch_size: int = Field(default=10, description="Batch size for Ollama requests")


class SanitizationConfig(BaseModel):
    """Sanitization configuration."""

    backup_enabled: bool = Field(default=True, description="Create backups")
    backup_dir: str = Field(default="backups", description="Backup directory")
    dry_run_default: bool = Field(default=False, description="Dry run by default")
    methods: Dict[str, bool] = Field(
        default_factory=lambda: {
            "redact": True,
            "remove": True,
            "anonymize": True,
        },
        description="Enabled sanitization methods",
    )


class OutputConfig(BaseModel):
    """Output configuration."""

    format: str = Field(default="json", description="Output format")
    include_reasoning: bool = Field(
        default=True, description="Include AI reasoning in reports"
    )
    verbosity: str = Field(default="normal", description="Verbosity level")
    pretty_json: bool = Field(default=True, description="Pretty print JSON")


class LoggingConfig(BaseModel):
    """Logging configuration."""

    level: str = Field(default="INFO", description="Logging level")
    file: str = Field(default="fbsanitize.log", description="Log file path")
    console: bool = Field(default=True, description="Log to console")


class Config(BaseModel):
    """Main configuration."""

    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    analysis: AnalysisConfig = Field(default_factory=AnalysisConfig)
    sanitization: SanitizationConfig = Field(default_factory=SanitizationConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)

    @classmethod
    def from_yaml(cls, path: Path) -> "Config":
        """Load configuration from YAML file."""
        try:
            with open(path, "r") as f:
                data = yaml.safe_load(f)
            return cls(**data)
        except FileNotFoundError:
            logger.warning(f"Config file not found: {path}, using defaults")
            return cls()
        except Exception as e:
            logger.error(f"Error loading config from {path}: {e}")
            return cls()

    @classmethod
    def get_default_config_path(cls) -> Path:
        """Get the default configuration file path."""
        # Look for config in current directory first, then package directory
        current_dir_config = Path("config/config.yaml")
        if current_dir_config.exists():
            return current_dir_config

        default_config = Path("config/default_config.yaml")
        if default_config.exists():
            return default_config

        # Fall back to package directory
        package_dir = Path(__file__).parent.parent.parent
        return package_dir / "config" / "default_config.yaml"

    @classmethod
    def load(cls, config_path: Optional[Path] = None) -> "Config":
        """Load configuration from file or use defaults."""
        if config_path is None:
            config_path = cls.get_default_config_path()

        if config_path.exists():
            logger.info(f"Loading configuration from {config_path}")
            return cls.from_yaml(config_path)
        else:
            logger.info("Using default configuration")
            return cls()

    def setup_logging(self) -> None:
        """Configure logging based on settings."""
        level = getattr(logging, self.logging.level.upper(), logging.INFO)

        handlers = []
        if self.logging.console:
            handlers.append(logging.StreamHandler())
        if self.logging.file:
            handlers.append(logging.FileHandler(self.logging.file))

        logging.basicConfig(
            level=level,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=handlers,
        )
