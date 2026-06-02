# Web Scrapper

A Python project for loading consolidated data, fetching Meydan API activities, and running reconciliation for a jurisdiction.

## Prerequisites

- Python 3.12 or later
- `uv` installed and configured for your environment
- `poetry` available via `uv` or installed globally

## Setup

Open a terminal in the project root and run:

```bash
cd /workspaces/Web-Scrapper
uv poetry install
```

If you prefer to use an interactive shell, you can also run:

```bash
uv poetry shell
```

## Interactive CLI Tool (Recommended)

The easiest and most flexible way to manage all scrapers is using the interactive CLI tool.

### Quick Start

```bash
# Launch interactive CLI menu
uv run python -m cli.main

# Run specific scraper directly (non-interactive)
uv run python -m cli.main --scraper ancfz

# Quiet mode (less verbose output)
uv run python -m cli.main --scraper ajman --quiet
```

### Interactive Menu Workflow

When you launch the CLI, you'll see:

```
Available Scrapers:

1. ANCFZ
   Description: Al Ain Customs and Free Zone Activities (TablePress, no pagination)
   URL: https://ancfz.ae/business-activities/

2. Ajman
   Description: Ajman Activities with Pagination (Next button pagination)
   URL: https://ajman.ae/en/business/

3. Meydan
   Description: Meydan Free Zone Activities (API fetch)
   URL: https://sb.meydanfz.ae/rest/v1/Activity%20List

4. Shams
   Description: Shams Free Zone Activities (TablePress, no pagination)
   URL: https://shamsfz.ae/business-setup/business-activities/

5. SPC
   Description: SPC Free Zone Activities (pagination with Next button)
   URL: https://www.spcfz.ae/business-activities/

6. IFZA
   Description: IFZA (International Free Zone Authority) Activities (pagination with Next button)
   URL: https://activities.ifza.com/

7. View Database Statistics
8. Exit
```

**Then for each scraper:**

1. **Select scraper** - Choose from numbered menu
2. **Review execution plan** - See all 4 commands that will run
3. **Confirm to proceed** - Yes/No prompt
4. **Execute step-by-step** - For each command:
   - See description and command
   - Confirm: "Run this command? (y/n)"
   - Watch verbose output
   - Confirm: "Continue to next command? (y/n)"
5. **View summary** - Success/failure count
6. **Data auto-saved** - To database and CSV files

### CLI Features

✅ **Interactive Menu** - Select scraper from list  
✅ **Execution Plan Preview** - See all commands before running  
✅ **Step-by-Step Confirmation** - Confirm before each command  
✅ **Verbose Output** - See detailed logs and progress  
✅ **Progress Tracking** - Track success/failure per step  
✅ **Database Integration** - Auto-save to JSONL database  
✅ **Multi-jurisdiction** - ANCFZ, Ajman, Meydan, Shams, SPC, IFZA  
✅ **Flexible Configuration** - Easy to add new scrapers  
✅ **Database Statistics** - View stored records per jurisdiction  
✅ **Rollback Capable** - Skip commands or stop at any time  
✅ **Full Logging** - Detailed logs in `logs/` folder  
✅ **Single & Multi-page Support** - TablePress & pagination with Next button  

### Command-Line Options

```bash
# Interactive mode (default)
uv run python -m cli.main

# Run specific scraper
uv run python -m cli.main --scraper ancfz
uv run python -m cli.main --scraper ajman
uv run python -m cli.main --scraper meydan
uv run python -m cli.main --scraper shams
uv run python -m cli.main --scraper spc
uv run python -m cli.main --scraper ifza

# Quiet mode (minimal output)
uv run python -m cli.main --quiet
uv run python -m cli.main --scraper ancfz --quiet

# View system architecture
uv run python cli/demo.py

# View quick reference guide
bash CLI_QUICK_REFERENCE.sh
```

### What Each Scraper Does

Each scraper runs **4 main commands**:

1. **Extract activities** - Web scraper or API client fetches data
2. **Load consolidated data** - Reference data for reconciliation
3. **Run reconciliation (dry-run)** - Match scraped activities with database
4. **Load to database** - Save normalized activities to JSONL database

### Output Files

After running a scraper, you'll get:

```
data/fetched/{jurisdiction}_scraped_activities.csv    (normalized for reconciliation)
data/output/{jurisdiction}_scraped_raw_rows.csv       (raw extracted data)
data/database/activities_{jurisdiction}.jsonl        (JSONL database)
logs/cli.log                                          (CLI logs)
logs/cli_executor.log                                 (executor logs)
logs/scrape_{jurisdiction}.log                        (scraper logs)
```

### Database Format

Stored in **JSONL** (JSON Lines) format in `data/database/`:
- One JSON record per line
- Includes: `id`, `jurisdiction`, `timestamp`, all CSV fields
- Easy to query and export
- Can be exported back to CSV

Example record:
```json
{
  "id": "ancfz_0",
  "jurisdiction": "ANCFZ",
  "timestamp": "2026-06-01T09:42:27.631000",
  "source_type": "web_scrape",
  "official_code": "1812011",
  "activity_name": "Service Activities Related To Printing",
  "activity_name_normalized": "service activity related to printing",
  "official_category": "Services",
  "official_status": null,
  "official_notes": "Binding of printed sheets..."
}
```

## Run the project

Run the project commands from the repository root.

### 1. Scrape Web Activities

#### Scrape ANCFZ Activities (No Pagination)

```bash
uv run python scripts/scrape_ancfz.py
```

**Features:**
- Extracts activities from ANCFZ TablePress tables
- No pagination - all data loaded on single page
- Deduplicates rows by activity code + activity name
- **Extracts ~888 unique activities**
- Output: `data/fetched/ancfz_scraped_activities.csv`

Optional flags:
```bash
uv run python scripts/scrape_ancfz.py --headed  # Show browser window
uv run python scripts/scrape_ancfz.py --url "https://ancfz.ae/business-activities/"  # Custom URL
```

#### Scrape Ajman Activities (With Pagination)

```bash
uv run python scripts/scrape_ajman.py
```

**Features:**
- Extracts activities from Ajman paginated table
- Clicks "Next" button to fetch all pages
- Deduplicates rows by activity number + ISIC code + activity name
- Output: `data/fetched/ajman_scraped_activities.csv`

Optional flags:
```bash
uv run python scripts/scrape_ajman.py --headed  # Show browser window
uv run python scripts/scrape_ajman.py --url "https://ajman-url/"  # Custom URL
```

#### Environment Variables

Create or update `.env` file:
```env
ANCFZ_URL=https://ancfz.ae/business-activities/
AJMAN_URL=https://your-ajman-url/
OPENAI_API_KEY=sk-...
SUPABASE_URL=https://...
SUPABASE_SERVICE_ROLE_KEY=...
```

### 2. Load consolidated data

```bash
uv run python scripts/load_consolidated.py --jurisdiction Meydan
```

### 3. Fetch Meydan API activities

```bash
uv run python scripts/fetch_meydan_api.py
```

### 4. Run reconciliation (dry run)

```bash
uv run python scripts/run_reconciliation.py --jurisdiction ANCFZ --fetched-csv data/fetched/ancfz_scraped_activities.csv
```

### 5. Run reconciliation and apply changes

```bash
uv run python scripts/run_reconciliation.py --jurisdiction ANCFZ --fetched-csv data/fetched/ancfz_scraped_activities.csv --apply
```

## CSV Structure

### Fetched CSV Format (Normalized for Reconciliation)

The `data/fetched/*_scraped_activities.csv` files contain normalized activity data:

| Column | Description |
|--------|-------------|
| `jurisdiction` | Source jurisdiction (ANCFZ, Ajman, etc.) |
| `source_type` | Source type (web_scrape, api) |
| `official_code` | Activity/License code from the source |
| `activity_name` | Original activity name |
| `activity_name_normalized` | Normalized name for fuzzy matching |
| `official_category` | Category (Services, Trading, etc.) |
| `official_status` | Status if available |
| `official_risk_rating` | Risk rating if available |
| `official_industry_risk` | Industry risk if available |
| `official_dnfbp` | DNFBP indicator if available |
| `official_third_party` | Third party info if available |
| `official_when` | Date/time info if available |
| `official_notes` | Description/notes field |
| `raw_payload` | JSON with all extracted fields |
| `source_row_hash` | SHA256 hash for deduplication |

### Raw CSV Format

The `data/output/*_scraped_raw_rows.csv` files contain the original extracted data before normalization.

**ANCFZ Raw CSV Columns:**
- category
- activity_code
- activity_name
- description
- additional_approval

**Ajman Raw CSV Columns:**
- activity_number
- isic_code
- license_type
- activity_name
- description

## Scraper Architecture

### Table Extraction Strategy

- **ANCFZ**: Uses JavaScript evaluation to extract all TablePress tables at once (no pagination)
- **Ajman**: Clicks "Next" button between pages, waits for table content to change

### Deduplication

- **ANCFZ**: Deduplicates by `activity_code + activity_name`
- **Ajman**: Deduplicates by `activity_number + isic_code + activity_name`

## CLI Architecture

The CLI system is located in the `cli/` folder and consists of modular components:

### Components

1. **cli/scrapers_config.py** - Scraper configurations
   - Defines all available scrapers as `ScraperConfig` objects
   - Stores metadata, URLs, and commands for each scraper
   - Easy to add new scrapers by extending the `SCRAPERS` dictionary

2. **cli/executor.py** - Command executor
   - Runs commands with subprocess
   - Provides step-by-step confirmation prompts
   - Captures and displays verbose output
   - Tracks success/failure for each step

3. **cli/database_handler.py** - Database operations
   - Loads CSV data into JSONL database format
   - Stores records with jurisdiction and timestamp
   - Provides statistics and export functionality
   - Located in `data/database/`

4. **cli/main.py** - Interactive CLI interface
   - Displays menu of available scrapers
   - Shows execution plan before running
   - Manages the main CLI loop
   - Supports both interactive and non-interactive modes

### Adding a New Scraper

To add a new scraper (e.g., "Dubai FZA"), follow these steps:

1. **Create a scraper module** in `src/activity_sync/` (e.g., `dubai_fza_scraper.py`)

2. **Create a script** in `scripts/` (e.g., `scrape_dubai_fza.py`)

3. **Update settings.py** to add the new jurisdiction URL:
   ```python
   dubai_fza_url: str
   # In from_env():
   dubai_fza_url=os.getenv("DUBAI_FZA_URL", "https://dubai-fza-url/"),
   ```

4. **Add to CLI configuration** in `cli/scrapers_config.py`:
   ```python
   SCRAPERS["dubai_fza"] = ScraperConfig(
       id="dubai_fza",
       name="Dubai FZA",
       description="Dubai Free Zone Activities",
       url="https://dubai-fza-url/",
       output_csv="data/fetched/dubai_fza_scraped_activities.csv",
       raw_output_csv="data/output/dubai_fza_scraped_raw_rows.csv",
       commands=[
           ("Extract activities from Dubai FZA", "uv run python scripts/scrape_dubai_fza.py"),
           ("Load consolidated data", "uv run python scripts/load_consolidated.py --jurisdiction DubaiFZA"),
           ("Run reconciliation (dry-run)", "uv run python scripts/run_reconciliation.py --jurisdiction DubaiFZA --fetched-csv data/fetched/dubai_fza_scraped_activities.csv"),
           ("Load to database", "uv run python -c \"from cli.database_handler import DatabaseHandler; DatabaseHandler().load_from_csv('DubaiFZA', 'data/fetched/dubai_fza_scraped_activities.csv', 'activities')\""),
       ],
       db_table="activities",
   )
   ```

5. **Run CLI** and the new scraper will appear in the menu!

### Extending the System

The CLI system is designed to be flexible:

- **Add custom commands**: Modify command list in `ScraperConfig`
- **Change database format**: Extend `DatabaseHandler` for different storage
- **Add new output formats**: Create export methods in `DatabaseHandler`
- **Customize executor behavior**: Modify `CommandExecutor` for different prompt styles
- **Add pre/post hooks**: Extend `ScraperCLI` for validation or cleanup

## Notes

- Ensure any required environment variables or configuration files are set before running the commands.
- Use the `--jurisdiction ANCFZ` or `--jurisdiction Ajman` flag to target the jurisdiction for reconciliation.
- The `--apply` flag enables write/apply mode for reconciliation.
- Debug screenshots and HTML are saved in `data/output/` with timestamps.
- Database records are stored in JSONL format in `data/database/` for easy querying and export.

## Documentation & Resources

### Quick Reference Guide

View the interactive quick reference guide:

```bash
bash CLI_QUICK_REFERENCE.sh
```

This shows:
- How to launch the CLI
- Available scrapers and their features
- Execution workflow
- Output file locations
- Troubleshooting tips
- Adding new scrapers
- Example session walkthrough

### Architecture Demo

View the CLI system architecture and configuration:

```bash
uv run python cli/demo.py
```

This demonstrates:
- Available scrapers and their configurations
- How to add a new scraper
- CLI features and capabilities
- Database structure
- Typical execution flow

### Project Structure

```
Web-Scrapper/
├── cli/                          # Interactive CLI system
│   ├── __init__.py
│   ├── main.py                   # Main CLI interface
│   ├── scrapers_config.py        # Scraper configurations
│   ├── executor.py               # Command executor
│   ├── database_handler.py       # Database operations
│   └── demo.py                   # Architecture demo
│
├── scripts/                       # Scraper entry scripts
│   ├── scrape_ancfz.py
│   ├── scrape_ajman.py
│   ├── fetch_meydan_api.py
│   ├── load_consolidated.py
│   └── run_reconciliation.py
│
├── src/activity_sync/             # Core scraper modules
│   ├── ancfz_scraper.py          # ANCFZ scraper
│   ├── ajman_scraper.py          # Ajman scraper
│   ├── meydan_api_client.py      # Meydan API client
│   ├── jurisdiction_reconciler.py
│   ├── consolidated_loader.py
│   ├── openai_service.py
│   ├── supabase_repository.py
│   ├── text_utils.py
│   └── settings.py
│
├── data/
│   ├── fetched/                   # Normalized CSV outputs
│   ├── output/                    # Raw CSV + debug files
│   ├── database/                  # JSONL database files
│   └── base/                      # Consolidated reference data
│
├── logs/                          # Application logs
├── README.md                      # This file
├── CLI_QUICK_REFERENCE.sh        # Quick reference guide
├── pyproject.toml                # Project dependencies
└── .env                          # Environment variables

```

### Key Files

| File | Purpose |
|------|---------|
| `cli/main.py` | Entry point for interactive CLI |
| `cli/scrapers_config.py` | Define all available scrapers |
| `cli/executor.py` | Execute commands with prompts |
| `cli/database_handler.py` | Manage JSONL database |
| `README.md` | Full documentation (you are here) |
| `CLI_QUICK_REFERENCE.sh` | Quick reference guide |
| `cli/demo.py` | Architecture demonstration |

### Common Tasks

**Run the interactive CLI:**
```bash
uv run python -m cli.main
```

**Run specific scraper:**
```bash
uv run python -m cli.main --scraper ancfz
```

**View database statistics:**
```bash
uv run python -m cli.main
# Select option 4 from menu
```

**Export database to CSV:**
```bash
uv run python -c "
from cli.database_handler import DatabaseHandler
db = DatabaseHandler()
db.export_to_csv('ANCFZ', 'exported_ancfz.csv')
"
```

**View logs:**
```bash
tail -f logs/cli.log           # CLI logs
tail -f logs/cli_executor.log  # Executor logs
tail -f logs/scrape_ancfz.log  # Scraper logs
```

**Check environment:**
```bash
python --version              # Should be 3.12+
uv --version                  # Check uv installation
which poetry                  # Check poetry installation
```

### Support & Troubleshooting

For detailed troubleshooting, run:
```bash
bash CLI_QUICK_REFERENCE.sh
```

And check the **Troubleshooting** section for:
- Command failures
- Missing data in database
- CSV file not found errors
- Browser not working
- Module import errors

### Contact & Contributions

- **Issues**: Check the logs in `logs/` folder
- **Debug**: Run scraper with `--headed` flag to see browser
- **Custom Scraper**: Follow "Adding a New Scraper" section above
