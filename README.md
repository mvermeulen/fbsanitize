# Facebook Content Sanitizer

A Python tool that analyzes Facebook data archives using Ollama AI to identify sensitive content and automate sanitization.

## Features

- 🔍 **AI-Powered Analysis** - Uses Ollama (llama3:8b) to identify sensitive content
- 🛡️ **Privacy-Focused** - All processing happens locally, no data sent to external services
- 🤖 **Automated Sanitization** - Scrub sensitive content with backup and dry-run modes
- 📊 **Detailed Reports** - Generate comprehensive analysis reports in JSON/HTML format
- ✅ **Safe by Default** - Automatic backups before any modifications

## Installation

### Prerequisites

1. **Python 3.9+** - [Download Python](https://www.python.org/downloads/)
2. **Ollama** - [Install Ollama](https://ollama.ai/)
3. **llama3:8b model** - Pull the model:
   ```bash
   ollama pull llama3:8b
   ```

### Install fbsanitize

```bash
# Clone or navigate to the project directory
cd /home/mev/source/fbsanitize

# Install in development mode
pip install -e ".[dev]"
```

## Getting Your Facebook Data

1. Go to [Facebook Settings > Your Facebook Information](https://www.facebook.com/settings?tab=your_facebook_information)
2. Click **Download Your Information**
3. Select:
   - Format: **JSON** (recommended)
   - Media Quality: Low (unless you need to analyze photos/videos)
   - Date Range: All time or custom range
4. Click **Create File** and wait for Facebook to prepare your archive
5. Download the ZIP file when ready

## Usage

### Analyze Your Facebook Archive

```bash
# Analyze a Facebook archive and generate suggestions
fbsanitize analyze facebook-data.zip --output analysis_report.json

# View the analysis report
cat analysis_report.json
```

### Preview Sanitization (Dry Run)

```bash
# See what would be changed without modifying anything
fbsanitize sanitize facebook-data.zip --dry-run --output preview.json
```

### Apply Sanitization

```bash
# Sanitize content based on AI suggestions (creates backup automatically)
fbsanitize sanitize facebook-data.zip --output sanitized-data.zip

# The original data is backed up to backups/ directory
```

### Generate HTML Report

```bash
# Create a detailed HTML report of the analysis
fbsanitize report analysis_report.json --format html --output report.html
```

## Configuration

Create a custom configuration file at `config/config.yaml`:

```yaml
# Ollama settings
ollama:
  model: llama3:8b
  host: http://localhost:11434
  timeout: 60

# Analysis settings
analysis:
  sensitivity: medium  # low, medium, high
  categories:
    - personal_info
    - controversial_opinions
    - outdated_views
    - embarrassing_content
    - location_data

# Sanitization settings
sanitization:
  backup_enabled: true
  backup_dir: backups
  dry_run_default: false
```

Use custom config:
```bash
fbsanitize analyze facebook-data.zip --config config/config.yaml
```

## What Gets Analyzed?

The tool examines:
- **Posts** - Status updates, shared content, reactions
- **Comments** - Your comments on posts
- **Messages** - Private messages and group chats
- **Profile Information** - About section, work history, education

The AI looks for:
- Personal identifiable information (PII)
- Controversial or sensitive opinions
- Outdated views that may not reflect current beliefs
- Potentially embarrassing content
- Excessive location data
- Other privacy concerns

## Development

### Running Tests

```bash
# Run all tests with coverage
pytest

# Run specific test file
pytest tests/test_analyzer.py -v

# Generate HTML coverage report
pytest --cov-report=html
open htmlcov/index.html
```

### Project Structure

```
fbsanitize/
├── src/fbsanitize/
│   ├── __init__.py
│   ├── cli.py              # Command-line interface
│   ├── config.py           # Configuration management
│   ├── extractor.py        # ZIP extraction and parsing
│   ├── analyzer.py         # Ollama integration
│   ├── sanitizer.py        # Content scrubbing
│   └── models.py           # Data models
├── tests/
│   ├── conftest.py         # Pytest fixtures
│   ├── test_extractor.py
│   ├── test_analyzer.py
│   ├── test_sanitizer.py
│   ├── test_cli.py
│   └── test_models.py
├── config/
│   └── default_config.yaml
├── examples/
│   └── sample_analysis.json
├── pyproject.toml
└── README.md
```

## Privacy & Security

- ✅ All processing is done **locally** on your machine
- ✅ No data is sent to external services (except local Ollama)
- ✅ Original data is **never modified** without explicit confirmation
- ✅ Automatic backups before any sanitization
- ✅ Dry-run mode to preview changes safely

## License

MIT License - See LICENSE file for details

## Contributing

Contributions welcome! Please ensure:
- All tests pass (`pytest`)
- Code coverage remains ≥80%
- Follow existing code style
- Add tests for new features

## Troubleshooting

### Ollama Connection Error

```bash
# Check if Ollama is running
ollama list

# Start Ollama if needed (depends on installation method)
# Then verify the model is available
ollama pull llama3:8b
```

### ZIP Extraction Error

Ensure the ZIP file is a valid Facebook data export in JSON format.

### Low Coverage Warning

If you see coverage warnings during development:
```bash
pytest --cov-report=term-missing
# This shows which lines aren't covered
```

## Roadmap

- [ ] Support for photo/video content analysis
- [ ] Web UI for easier interaction
- [ ] Batch processing for multiple archives
- [ ] Custom sanitization rules
- [ ] Export to different formats
