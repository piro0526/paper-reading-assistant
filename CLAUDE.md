# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

An arXiv paper processing pipeline that automatically generates:
1. Full paper in Markdown format
2. Summary text (generated via Gemini API)
3. Audio narration of the summary (via Gemini TTS)

**Key Constraint**: Only works with arXiv papers that have HTML versions available (not all papers have this).

## Tech Stack & Package Manager

- **Package Manager**: [uv](https://github.com/astral-sh/uv) - all Python commands must use `uv run`
- **Python**: 3.10+
- **APIs**: Gemini API (for both summary generation and TTS)
- **Key Libraries**: httpx, google-generativeai, markdownify, beautifulsoup4, click

## Development Commands

### Setup
```bash
# Install dependencies (including dev dependencies)
uv sync --extra dev
```

### Running the Application
```bash
# Via main.py
uv run python main.py "https://arxiv.org/abs/2301.12345"

# Via package entry point
uv run paper-reading-assistant "https://arxiv.org/abs/2301.12345"

# With options
uv run python main.py "https://arxiv.org/abs/2301.12345" --output-dir ./my-papers --api-key "key"
```

### Testing
```bash
# Run all tests
uv run pytest

# Run with coverage (configured in pytest.ini)
uv run pytest --cov

# Run specific test file
uv run pytest tests/test_arxiv.py

# Run specific test function
uv run pytest tests/test_arxiv.py::test_extract_paper_id
```

### Code Quality
```bash
# Lint with Ruff
uv run ruff check src/
```

## Architecture

### Pipeline Flow
The application follows a strict **sequential pipeline** orchestrated by `Pipeline` class in [pipeline.py](src/paper_reading_assistant/pipeline.py):

1. **arXiv Processing** ([arxiv.py](src/paper_reading_assistant/arxiv.py))
   - Extract paper ID from URL
   - Check HTML availability (returns 404 if no HTML version exists)
   - Fetch HTML content

2. **Image Processing** ([images.py](src/paper_reading_assistant/images.py))
   - Extract image URLs from HTML
   - Download images to `output/{paper_id}/images/`
   - Create URL mapping for later replacement

3. **Conversion** ([convert.py](src/paper_reading_assistant/convert.py))
   - Convert arXiv HTML to Markdown using markdownify

4. **Image URL Replacement** ([images.py](src/paper_reading_assistant/images.py))
   - Replace image URLs in Markdown with local paths

5. **Normalization** ([normalize.py](src/paper_reading_assistant/normalize.py))
   - Clean up Markdown (whitespace, headings, equations)
   - Validate quality (minimum length, structure checks)

6. **Summary Generation** ([summary.py](src/paper_reading_assistant/summary.py))
   - Call Gemini API with full Markdown to generate summary
   - Target: ~800-1200 characters (≈3 minutes of audio)

7. **Text-to-Speech** ([tts.py](src/paper_reading_assistant/tts.py))
   - Generate audio from summary using Gemini TTS

### Supporting Modules

- **CLI** ([cli.py](src/paper_reading_assistant/cli.py)): Click-based argument parsing, environment variable handling
- **I/O Management** ([io.py](src/paper_reading_assistant/io.py)): `OutputManager` class handles all file paths and saves outputs to `output/{paper_id}/`
- **Image Processing** ([images.py](src/paper_reading_assistant/images.py)): Downloads images from arXiv HTML, saves to `images/` directory with naming pattern `{paper_id}_img_{index}.{ext}`, replaces Markdown image URLs with local paths
- **Logging** ([logging.py](src/paper_reading_assistant/logging.py)): Configures file and console logging, each run creates `run.log` in output directory

### Output Structure
```
output/{paper_id}/
├── paper.md          # Full paper in Markdown (image URLs replaced with local paths)
├── summary.txt       # Generated summary text
├── summary.wav       # Audio narration
├── images/           # Downloaded images
│   ├── {paper_id}_img_1.png
│   ├── {paper_id}_img_2.jpg
│   └── ...
└── run.log          # Execution log
```

### Error Handling
- Each module defines custom exceptions (e.g., `ArxivError`, `PipelineError`)
- Pipeline catches exceptions, logs with traceback, and raises `PipelineError`
- All pipeline steps are logged with progress indicators

## Testing Strategy

- **Test Coverage**: 60% overall, 100% for core logic modules
- **Location**: `tests/` directory, one file per module
- **Mocking**: Uses `pytest-mock` for HTTP requests and API calls
- **Coverage Reports**: HTML reports generated in `htmlcov/` directory

## API Key Management

The Gemini API key is required and can be provided via:
1. Environment variable: `GEMINI_API_KEY`
2. Command-line flag: `--api-key` or `-k`

The CLI automatically reads from `GEMINI_API_KEY` via Click's `envvar` parameter.

## Common Gotchas

- **arXiv HTML availability**: Not all arXiv papers have HTML versions. Always check availability first (handled in pipeline step 1).
- **Paper ID format**: Supports both `2301.12345` and `2301.12345v1` (version-specific) formats.
- **Output file naming**: Audio file is saved as `.wav` not `.mp3` (see `io.py:38`).
- **Package execution**: Use `uv run` for all Python commands, not bare `python` or `pytest`.
