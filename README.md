# Web Scrapper (Jurisdiction Activity Sync)

A multi-jurisdiction web scraping and data reconciliation tool for business activities across various UAE free zones.

## Features

- **Interactive CLI**: Unified interface to manage all scrapers and reconciliation processes.
- **Multi-Jurisdiction Support**: Supports ANCFZ, Ajman, Meydan (API), Shams, SPC, IFZA, and RAKEZ.
- **Automated Reconciliation**: Fuzzy matching and synchronization of scraped data with a consolidated base list.
- **Step-by-Step Execution**: Detailed control over extraction, loading, and database updates.
- **Data Persistence**: Local JSONL database backup and Supabase integration.

## Prerequisites

- **Python 3.12+**
- **uv**: Fast Python package installer and resolver.
- **Environment Variables**: See `.env.example` for required keys (OpenAI, Supabase, etc.).

## Installation

```bash
uv sync
```

## Usage

### Interactive CLI (Recommended)

The easiest way to run any scraper or reconciliation task:

```bash
uv run python -m cli.main
```

### Direct Scraper Execution

Run a specific jurisdiction directly using the CLI:

```bash
uv run python -m cli.main --scraper rakez
```

### Command Line Options

- `--scraper <name>`: Run a specific scraper (e.g., `rakez`, `ancfz`, `spc`).
- `--quiet`: Minimal output mode.
- `--help`: Show available options.

## Project Structure

- `cli/`: Core CLI logic and scraper configurations.
- `scripts/`: Entry point scripts for individual scrapers and utilities.
- `src/activity_sync/`: Core scraper modules and business logic.
- `data/`: Data storage (fetched CSVs, database files, reference data).
- `logs/`: Application execution logs.

## Output Files

After running a scraper, data is stored in:
- `data/fetched/`: Normalized CSV files.
- `data/database/`: JSONL database records.
- `data/output/`: Raw data and reconciliation audit reports (XLSX).

## License

Private Repository - All Rights Reserved.
