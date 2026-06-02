#!/usr/bin/env bash
# Web Scraper CLI - Quick Reference Guide

cat << 'EOF'

╔════════════════════════════════════════════════════════════════════════════╗
║                  WEB SCRAPER CLI - QUICK REFERENCE GUIDE                  ║
╚════════════════════════════════════════════════════════════════════════════╝


🚀 LAUNCH THE CLI
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Interactive menu (default - recommended):
  $ uv run python -m cli.main

Run specific scraper (non-interactive):
  $ uv run python -m cli.main --scraper ancfz
  $ uv run python -m cli.main --scraper ajman
  $ uv run python -m cli.main --scraper meydan

Quiet mode (minimal output):
  $ uv run python -m cli.main --quiet
  $ uv run python -m cli.main --scraper meydan --quiet


📋 AVAILABLE SCRAPERS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. ANCFZ (Al Ain Customs & Free Zone)
   └─ Type: TablePress (no pagination)
   └─ Records: 888 activities
   └─ URL: https://ancfz.ae/business-activities/

2. Ajman
   └─ Type: HTML table (pagination with Next button)
   └─ Records: Multiple pages
   └─ URL: https://ajman.ae/en/business/

3. Meydan (Free Zone)
   └─ Type: REST API
   └─ Records: Full pagination
   └─ URL: https://sb.meydanfz.ae/rest/v1/Activity%20List

4. View Database Statistics
   └─ Show count of activities stored per jurisdiction

5. Exit
   └─ Close the CLI


🔄 EXECUTION WORKFLOW
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Select scraper from menu (1-5)
Step 2: Review execution plan (shows 4 commands)
Step 3: Confirm to proceed (y/n)
Step 4: For each command:
        - See description
        - Confirm: "Run this command? (y/n)"
        - Watch verbose output
        - Confirm: "Continue to next command? (y/n)"
Step 5: View execution summary
Step 6: Data automatically saved to database


📚 WHAT EACH COMMAND DOES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Command 1: Extract activities
   └─ Runs web scraper or API client
   └─ Fetches activities from the jurisdiction website/API
   └─ Saves raw data and normalized CSV

Command 2: Load consolidated data
   └─ Loads reference/base data
   └─ Required for reconciliation step

Command 3: Run reconciliation (dry-run)
   └─ Matches scraped activities with consolidated database
   └─ Suggests new activities or existing matches
   └─ No changes are made (dry-run mode)

Command 4: Load to database
   └─ Saves normalized activities to JSONL database
   └─ Located in data/database/


💾 OUTPUT FILES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Scraper CSV files:
  data/fetched/{jurisdiction}_scraped_activities.csv     (normalized)
  data/output/{jurisdiction}_scraped_raw_rows.csv        (raw)

Database:
  data/database/activities_{jurisdiction}.jsonl         (JSONL format)

Logs:
  logs/cli.log                                           (main CLI logs)
  logs/cli_executor.log                                  (executor logs)
  logs/scrape_{jurisdiction}.log                         (scraper logs)

Debug artifacts:
  data/output/{jurisdiction}_loaded_*.html               (debug HTML)
  data/output/{jurisdiction}_loaded_*.png                (debug screenshots)


🗄️  DATABASE STATISTICS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

View statistics (select option 4 from CLI menu):
  Shows count of activities for each jurisdiction in database

Export from database to CSV:
  $ uv run python -c "
    from cli.database_handler import DatabaseHandler
    db = DatabaseHandler()
    db.export_to_csv('ANCFZ', 'my_export.csv')
  "

Query database with Python:
  $ uv run python -c "
    import json
    with open('data/database/activities_ancfz.jsonl') as f:
        for line in f:
            record = json.loads(line)
            print(record['activity_name'])
  "

Query with jq (if installed):
  $ cat data/database/activities_ancfz.jsonl | jq '.activity_name'


🔧 ADDING A NEW SCRAPER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Example: Add "Dubai FZA" scraper

Step 1: Create scraper module
   File: src/activity_sync/dubai_fza_scraper.py
   └─ Implement DubaiFZAScraper class
   └─ Similar structure to AncfzScraper

Step 2: Create entry script
   File: scripts/scrape_dubai_fza.py
   └─ CLI entry point
   └─ Support --url and --headed flags

Step 3: Update settings
   File: src/activity_sync/settings.py
   └─ Add: dubai_fza_url: str field
   └─ Load from environment variable

Step 4: Update CLI configuration
   File: cli/scrapers_config.py
   └─ Add to SCRAPERS dictionary:

   SCRAPERS["dubai_fza"] = ScraperConfig(
       id="dubai_fza",
       name="Dubai FZA",
       description="Dubai Free Zone Activities",
       url="https://dubai-fza-url/",
       output_csv="data/fetched/dubai_fza_activities.csv",
       raw_output_csv="data/output/dubai_fza_raw_rows.csv",
       commands=[
           ("Extract activities", "uv run python scripts/scrape_dubai_fza.py"),
           ("Load consolidated", "uv run python scripts/load_consolidated.py --jurisdiction DubaiFZA"),
           ("Reconcile data", "uv run python scripts/run_reconciliation.py --jurisdiction DubaiFZA --fetched-csv data/fetched/dubai_fza_activities.csv"),
           ("Load to database", "uv run python -c \"from cli.database_handler import DatabaseHandler; DatabaseHandler().load_from_csv('DubaiFZA', 'data/fetched/dubai_fza_activities.csv')\""),
       ],
       db_table="activities",
   )

That's it! Dubai FZA will appear in the CLI menu automatically.


🐛 TROUBLESHOOTING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Command failed?
  ✓ Check logs in logs/ folder
  ✓ Re-run with --headed to see browser window
  ✓ Skip that command and continue with next one
  ✓ Review command output for error details

No data in database?
  ✓ Verify CSV was created successfully
  ✓ Check if "Load to database" command ran
  ✓ Check permissions on data/database/ folder
  ✓ Look at logs/cli_executor.log for errors

CSV file not found?
  ✓ Check scraper ran successfully (Step 1)
  ✓ Verify output path in ScraperConfig matches actual path
  ✓ Check logs for extraction errors
  ✓ Try running scraper manually: uv run python scripts/scrape_*.py

Browser not working?
  ✓ Run with --headed flag to see browser: uv run python scripts/scrape_*.py --headed
  ✓ Check network connectivity
  ✓ Try custom URL: uv run python scripts/scrape_*.py --url "https://..."

Module import errors?
  ✓ Ensure virtual environment is activated
  ✓ Run: uv poetry install to install dependencies
  ✓ Check Python version: python --version (should be 3.12+)


⚙️  ENVIRONMENT VARIABLES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Create .env file in project root:

ANCFZ_URL=https://ancfz.ae/business-activities/
AJMAN_URL=https://your-ajman-url/
OPENAI_API_KEY=sk-xxxxx
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_SERVICE_ROLE_KEY=xxxxx


📊 EXAMPLE SESSION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

$ uv run python -m cli.main

[CLI displays menu]

Select option (number): 1

[Execution plan displayed]

Do you want to proceed? (y/n): y

[STEP 1/4: Extract activities from ANCFZ]
Run this command? (y/n): y
$ uv run python scripts/scrape_ancfz.py
Opening ANCFZ URL: https://ancfz.ae/business-activities/
[... verbose output ...]
✓ Success: Extract activities from ANCFZ

Continue to next command? (y/n): y

[STEP 2/4: Load consolidated data]
Run this command? (y/n): y
$ uv run python scripts/load_consolidated.py --jurisdiction ANCFZ
[... verbose output ...]
✓ Success: Load consolidated data

Continue to next command? (y/n): y

[STEP 3/4: Run reconciliation (dry-run)]
Run this command? (y/n): y
$ uv run python scripts/run_reconciliation.py ...
[... verbose output ...]
✓ Success: Run reconciliation (dry-run)

Continue to next command? (y/n): y

[STEP 4/4: Load to database]
Run this command? (y/n): y
$ uv run python -c "..."
[... verbose output ...]
✓ Success: Load to database

[EXECUTION SUMMARY]
Total commands: 4
✓ Success: 4
✗ Failed: 0
⊘ Skipped: 0

✓ ANCFZ scraper completed!
  Status: All commands executed successfully!


📚 ADDITIONAL COMMANDS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

View system architecture demo:
  $ uv run python cli/demo.py

View this quick reference:
  $ bash CLI_QUICK_REFERENCE.sh

View logs in real-time:
  $ tail -f logs/cli.log
  $ tail -f logs/cli_executor.log
  $ tail -f logs/scrape_ancfz.log

Manual scraper commands (without CLI):
  $ uv run python scripts/scrape_ancfz.py
  $ uv run python scripts/scrape_ajman.py
  $ uv run python scripts/fetch_meydan_api.py


📖 DOCUMENTATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Full documentation:              README.md
Quick reference (this file):     CLI_QUICK_REFERENCE.sh
Architecture demo:               python cli/demo.py
Scraper configuration:           cli/scrapers_config.py
CLI main module:                 cli/main.py
Database handler:                cli/database_handler.py
Command executor:                cli/executor.py


════════════════════════════════════════════════════════════════════════════════

Ready to use! 🎉

Quick start:
  $ uv run python -m cli.main

EOF
