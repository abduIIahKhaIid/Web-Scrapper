#!/usr/bin/env python
"""
Demo script showing CLI structure and how to extend it.
This demonstrates the architecture without running actual scrapers.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from cli.scrapers_config import list_scrapers, SCRAPERS


def print_section(title):
    """Print a formatted section header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def demo_scrapers_config():
    """Demonstrate the scrapers configuration."""
    print_section("AVAILABLE SCRAPERS")
    
    scrapers = list_scrapers()
    for i, scraper in enumerate(scrapers, 1):
        print(f"\n{i}. {scraper.name}")
        print(f"   ID: {scraper.id}")
        print(f"   Description: {scraper.description}")
        print(f"   URL: {scraper.url}")
        print(f"   Output CSV: {scraper.output_csv}")
        print(f"   Database Table: {scraper.db_table}")
        print(f"   Commands: {len(scraper.commands)}")
        for j, (desc, cmd) in enumerate(scraper.commands, 1):
            print(f"      {j}. {desc}")


def demo_adding_scraper():
    """Demonstrate how to add a new scraper."""
    print_section("HOW TO ADD A NEW SCRAPER")
    
    print("""
Step 1: Create scraper module in src/activity_sync/
   File: src/activity_sync/my_scraper.py
   - Implement scraper class (similar to AncfzScraper)
   - Extract, normalize, and save data

Step 2: Create script in scripts/
   File: scripts/scrape_my_scraper.py
   - Import your scraper class
   - Provide CLI interface with --url and --headed flags

Step 3: Update settings.py
   - Add new_scraper_url field
   - Load from environment variable

Step 4: Update cli/scrapers_config.py
   - Add entry to SCRAPERS dictionary
   - Define name, url, description
   - List all commands to run (4-5 commands)
   - Specify database table

That's it! Your scraper appears in the CLI menu automatically.
""")
    
    print("\nExample ScraperConfig entry:")
    print("""
    SCRAPERS["my_scraper"] = ScraperConfig(
        id="my_scraper",
        name="My Scraper",
        description="Description of my jurisdiction",
        url="https://example.com/activities",
        output_csv="data/fetched/my_scraper_activities.csv",
        raw_output_csv="data/output/my_scraper_raw_rows.csv",
        commands=[
            ("Extract activities", "uv run python scripts/scrape_my_scraper.py"),
            ("Load consolidated", "uv run python scripts/load_consolidated.py --jurisdiction MyScraper"),
            ("Reconcile data", "uv run python scripts/run_reconciliation.py --jurisdiction MyScraper ..."),
            ("Load to database", "uv run python -c ..."),
        ],
        db_table="activities",
    )
""")


def demo_cli_features():
    """Demonstrate CLI features."""
    print_section("CLI FEATURES")
    
    features = [
        ("Interactive Menu", "Select scraper from numbered list"),
        ("Execution Plan", "View all commands before running"),
        ("Step-by-Step", "Confirm before each command"),
        ("Verbose Output", "See detailed logs and command output"),
        ("Progress Tracking", "Track success/failure for each step"),
        ("Database Integration", "Automatically save to JSONL database"),
        ("Statistics", "View stored records per jurisdiction"),
        ("Flexible", "Easy to add new scrapers"),
        ("Rollback Capable", "Skip commands or stop anytime"),
    ]
    
    for feature, description in features:
        print(f"✓ {feature:<25} - {description}")


def demo_database_structure():
    """Demonstrate database structure."""
    print_section("DATABASE STRUCTURE")
    
    print("""
Database files stored in: data/database/

Format: JSONL (JSON Lines) - one record per line

Example record:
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
  "official_notes": "Binding of printed sheets...",
  ...
}

Benefits:
- Easy to query with Python/jq
- Preserves all fields from CSV
- Adds metadata (id, jurisdiction, timestamp)
- Handles NaN/null values properly
- Can export back to CSV
""")


def demo_execution_flow():
    """Demonstrate typical execution flow."""
    print_section("TYPICAL EXECUTION FLOW")
    
    print("""
$ uv run python -m cli.main

Menu displayed:
  1. ANCFZ - Al Ain Customs and Free Zone Activities
  2. Ajman - Ajman Activities
  3. Meydan - Meydan Free Zone Activities
  4. View Database Statistics
  5. Exit

User selects: 1

Execution Plan shown:
  1. Extract activities from ANCFZ
  2. Load consolidated data
  3. Run reconciliation (dry-run)
  4. Load to database

Prompt: Execute all commands? (y/n): y

For each command:
  - Description displayed
  - Command shown (if verbose)
  - Prompt: Run this command? (y/n): y
  - Command executes with output
  - Prompt: Continue to next command? (y/n): y

Summary shown:
  Total commands: 4
  Success: 4
  Failed: 0
  Skipped: 0
""")


def main():
    """Run demo."""
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 78 + "║")
    print("║" + "  CLI SYSTEM ARCHITECTURE DEMO & CONFIGURATION GUIDE".center(78) + "║")
    print("║" + " " * 78 + "║")
    print("╚" + "=" * 78 + "╝")
    
    demo_scrapers_config()
    demo_adding_scraper()
    demo_cli_features()
    demo_database_structure()
    demo_execution_flow()
    
    print_section("GET STARTED")
    print("""
Run the interactive CLI:
  $ uv run python -m cli.main

Run specific scraper (non-interactive):
  $ uv run python -m cli.main --scraper ancfz

Quiet mode (less verbose):
  $ uv run python -m cli.main --quiet
""")
    
    print("\n" + "=" * 80)
    print("Demo complete! Ready to use the CLI system.")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
