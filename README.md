# Universal Website Scraper MVP

A robust, hybrid web scraper built with **FastAPI** and **Playwright**, featuring a clean frontend interface.

## Prerequisites

- Python 3.10+
- `pip`

## Quick Start

```bash
chmod +x run.sh
./run.sh
```

This script will:
1. Create a virtual environment (`venv`) if it doesn't exist.
2. Install Python dependencies.
3. Install Playwright browsers.
4. Launch the FastAPI server at `http://localhost:8000`.

Open **http://localhost:8000** in your browser to use the scraper.

## Features

- **Hybrid Scraping Engine**: Automatically switches between static (`httpx`) and dynamic (`playwright`) scraping based on page content analysis.
- **Advanced Interactions**:
  - **Infinite Scroll**: Scrapes down to depth 3+.
  - **Pagination**: Follows "Next" links if scrolling is insufficient.
  - **Click Handling**: Automatically finds and clicks "Load More" / "Show More" buttons.
- **Smart Parsing**:
  - Extracts semantic sections (`hero`, `nav`, `footer`, etc.).
  - Extracts Metadata, Links, Images, and Tables.
- **Noise Filtering**: Automatically hides common cookie banners and overlays before interaction.
- **API & UI**: Full REST API (`POST /scrape`) and a user-friendly Web UI with JSON download.

## API Usage

**POST** `/scrape`

```json
{
  "url": "https://example.com"
}
```

**Response**:
See [design_notes.md](design_notes.md) or the JSON output in the UI for details.

## Testing / Suggested URLs

- **Static**: `https://en.wikipedia.org/wiki/Artificial_intelligence` - Fast, static text extraction.
- **SPA/JS**: `https://vercel.com/` - Verifies JS rendering and parsing.
- **Pagination**: `https://news.ycombinator.com/` - Verifies interaction and multi-page scraping.

## Known Limitations

- **Interaction Depth**: Capped at 3 (pages or scroll expansions) to prevent infinite loops.
- **Timeouts**: Fixed timeouts (30s navigation, 10s static) are used.
- **Schemes**: Only HTTP/HTTPS supported.
