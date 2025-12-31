# Git File Management Guide for fbsanitize

## ✅ Files to CHECK INTO GIT (Commit These)

### Core Source Code
```
src/fbsanitize/
├── __init__.py
├── models.py
├── config.py
├── extractor.py
├── analyzer.py
├── sanitizer.py
└── cli.py
```
**Why**: Your application source code - essential for the project

### Tests
```
tests/
├── conftest.py
├── test_models.py
├── test_config.py
├── test_extractor.py
├── test_analyzer.py
├── test_sanitizer.py
└── test_cli.py
```
**Why**: Ensures code quality and helps other developers

### Configuration & Documentation
```
pyproject.toml           # Project dependencies and metadata
README.md                # User documentation
.gitignore              # Git ignore rules
config/default_config.yaml  # Default configuration template
examples/sample_analysis.json  # Example output for documentation
```
**Why**: Project setup, documentation, and examples

---

## ❌ Files to IGNORE (Already in .gitignore)

### User Data (Privacy-Sensitive)
```
*.zip                    # Facebook data archives
facebook-*/              # Extracted Facebook data
facebook_data/           # Extracted data directories
facebook_data_*/         # Timestamped extracted directories ⚠️ NEEDS FIX
backups/                 # Backup archives
```
**Why**: Contains user's private Facebook data - should NEVER be committed

### Generated Outputs
```
output/                  # Analysis output directory
reports/                 # Generated reports
*.json                   # Generated analysis files
  (except examples/*.json and config/*.json)
```
**Why**: Generated at runtime, not source code

### Python Build Artifacts
```
__pycache__/            # Python bytecode cache
*.pyc, *.pyo, *.pyd     # Compiled Python files
build/, dist/           # Build directories
*.egg-info/             # Package metadata
.pytest_cache/          # Pytest cache
.coverage, htmlcov/     # Coverage reports
```
**Why**: Generated during development/testing

### Virtual Environment
```
venv/                   # Your virtual environment
env/, .venv, ENV/       # Alternative venv names
```
**Why**: Environment-specific, recreated with `pip install`

### IDE & OS Files
```
.vscode/, .idea/        # IDE settings (personal preference)
*.swp, *.swo, *~        # Editor temporary files
.DS_Store               # macOS metadata
Thumbs.db               # Windows metadata
```
**Why**: Personal/system-specific, not part of the project

---

## ⚠️ Issue Found: Temporary Extracted Directories

I noticed these directories in your project:
```
./facebook_data_20251231_121922/
./facebook_data_20251231_122016/
./facebook_data_20251231_122040/
```

These are **temporary test data** created during test runs and should be ignored!

### Fix Required

Your `.gitignore` has:
```
facebook_data/
```

But the extractor creates timestamped directories like `facebook_data_YYYYMMDD_HHMMSS/`

---

## 🔧 Recommended .gitignore Update

Add this pattern to catch all timestamped directories:
```
facebook_data*/         # Catches facebook_data_* directories
```

---

## 📋 Quick Reference

### Before First Commit
```bash
# Initialize git (if not done)
git init

# Check what will be committed
git status

# Should see ONLY:
# - src/fbsanitize/*.py
# - tests/*.py
# - pyproject.toml
# - README.md
# - .gitignore
# - config/default_config.yaml
# - examples/sample_analysis.json

# Should NOT see:
# - venv/
# - facebook_data*/
# - *.zip files
# - __pycache__/
# - .coverage, htmlcov/
```

### Add and Commit
```bash
git add .
git commit -m "Initial commit: Facebook Content Sanitizer"
```

### Verify Nothing Sensitive
```bash
# Check for any .zip files
git ls-files | grep -i "\.zip"
# Should return nothing

# Check for facebook data
git ls-files | grep -i "facebook_data"
# Should return nothing
```

---

## 🎯 Summary

| Category | Action | Examples |
|----------|--------|----------|
| **Source Code** | ✅ Commit | `src/`, `tests/`, `*.py` |
| **Configuration** | ✅ Commit | `pyproject.toml`, `default_config.yaml` |
| **Documentation** | ✅ Commit | `README.md`, `examples/` |
| **User Data** | ❌ Ignore | `*.zip`, `facebook_data*/`, `backups/` |
| **Generated Files** | ❌ Ignore | `output/`, `*.json` (except examples) |
| **Build Artifacts** | ❌ Ignore | `__pycache__/`, `dist/`, `.coverage` |
| **Environment** | ❌ Ignore | `venv/`, `.venv` |
| **IDE/OS** | ❌ Ignore | `.vscode/`, `.DS_Store` |

---

## 🔒 Privacy Note

**CRITICAL**: Never commit:
- Facebook ZIP archives
- Extracted Facebook data
- Analysis reports with real user data
- Backup files

These contain sensitive personal information!
