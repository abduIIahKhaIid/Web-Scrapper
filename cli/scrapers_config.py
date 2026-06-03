"""Configuration for all available web scrapers."""

from typing import Dict, List, Tuple
from dataclasses import dataclass


@dataclass
class ScraperConfig:
    """Configuration for a single scraper."""
    
    id: str
    name: str
    description: str
    url: str
    output_csv: str
    raw_output_csv: str
    commands: List[Tuple[str, str]]  # (command_description, command_to_run)
    db_table: str


# Define all available scrapers
SCRAPERS: Dict[str, ScraperConfig] = {
    "ancfz": ScraperConfig(
        id="ancfz",
        name="ANCFZ",
        description="Al Ain Customs and Free Zone Activities (TablePress, no pagination)",
        url="https://ancfz.ae/business-activities/",
        output_csv="data/fetched/ancfz_scraped_activities.csv",
        raw_output_csv="data/output/ancfz_scraped_raw_rows.csv",
        commands=[
            (
                "Extract activities from ANCFZ",
                "uv run python scripts/scrape_ancfz.py"
            ),
            (
                "Load consolidated data (Base for reconciliation)",
                "uv run python scripts/load_consolidated.py --jurisdiction ANCFZ"
            ),
            (
                "Run reconciliation (Dry-run - reports only)",
                "uv run python scripts/run_reconciliation.py --jurisdiction ANCFZ --fetched-csv data/fetched/ancfz_scraped_activities.csv"
            ),
            (
                "Run reconciliation (Apply - saves to Supabase)",
                "uv run python scripts/run_reconciliation.py --jurisdiction ANCFZ --fetched-csv data/fetched/ancfz_scraped_activities.csv --apply"
            ),
            (
                "Backup raw fetched data to Supabase & Local",
                "uv run python -c \"from cli.database_handler import DatabaseHandler; DatabaseHandler().load_from_csv('ANCFZ', 'data/fetched/ancfz_scraped_activities.csv', 'activities')\""
            ),
        ],
        db_table="activities",
    ),
    
    "ajman": ScraperConfig(
        id="ajman",
        name="Ajman",
        description="Ajman Activities with Pagination (Next button pagination)",
        url="https://ajman.ae/en/business/",
        output_csv="data/fetched/ajman_scraped_activities.csv",
        raw_output_csv="data/output/ajman_scraped_raw_rows.csv",
        commands=[
            (
                "Extract activities from Ajman",
                "uv run python scripts/scrape_ajman.py"
            ),
            (
                "Load consolidated data (Base for reconciliation)",
                "uv run python scripts/load_consolidated.py --jurisdiction Ajman"
            ),
            (
                "Run reconciliation (Dry-run - reports only)",
                "uv run python scripts/run_reconciliation.py --jurisdiction Ajman --fetched-csv data/fetched/ajman_scraped_activities.csv"
            ),
            (
                "Run reconciliation (Apply - saves to Supabase)",
                "uv run python scripts/run_reconciliation.py --jurisdiction Ajman --fetched-csv data/fetched/ajman_scraped_activities.csv --apply"
            ),
            (
                "Backup raw fetched data to Supabase & Local",
                "uv run python -c \"from cli.database_handler import DatabaseHandler; DatabaseHandler().load_from_csv('Ajman', 'data/fetched/ajman_scraped_activities.csv', 'activities')\""
            ),
        ],
        db_table="activities",
    ),
    
    "meydan": ScraperConfig(
        id="meydan",
        name="Meydan",
        description="Meydan Free Zone Activities (API fetch)",
        url="https://sb.meydanfz.ae/rest/v1/Activity%20List",
        output_csv="data/fetched/meydan_api_activities.csv",
        raw_output_csv="data/output/meydan_api_activities_raw.csv",
        commands=[
            (
                "Fetch activities from Meydan API",
                "uv run python scripts/fetch_meydan_api.py"
            ),
            (
                "Load consolidated data (Base for reconciliation)",
                "uv run python scripts/load_consolidated.py --jurisdiction Meydan"
            ),
            (
                "Run reconciliation (Dry-run - reports only)",
                "uv run python scripts/run_reconciliation.py --jurisdiction Meydan --fetched-csv data/fetched/meydan_api_activities.csv"
            ),
            (
                "Run reconciliation (Apply - saves to Supabase)",
                "uv run python scripts/run_reconciliation.py --jurisdiction Meydan --fetched-csv data/fetched/meydan_api_activities.csv --apply"
            ),
            (
                "Backup raw fetched data to Supabase & Local",
                "uv run python -c \"from cli.database_handler import DatabaseHandler; DatabaseHandler().load_from_csv('Meydan', 'data/fetched/meydan_api_activities.csv', 'activities')\""
            ),
        ],
        db_table="activities",
    ),
    
    "shams": ScraperConfig(
        id="shams",
        name="Shams",
        description="Shams Free Zone Activities (TablePress, no pagination)",
        url="https://shamsfz.ae/business-setup/business-activities/",
        output_csv="data/fetched/shams_scraped_activities.csv",
        raw_output_csv="data/output/shams_scraped_raw_rows.csv",
        commands=[
            (
                "Extract activities from Shams",
                "uv run python scripts/scrape_shams.py"
            ),
            (
                "Load consolidated data (Base for reconciliation)",
                "uv run python scripts/load_consolidated.py --jurisdiction Shams"
            ),
            (
                "Run reconciliation (Dry-run - reports only)",
                "uv run python scripts/run_reconciliation.py --jurisdiction Shams --fetched-csv data/fetched/shams_scraped_activities.csv"
            ),
            (
                "Run reconciliation (Apply - saves to Supabase)",
                "uv run python scripts/run_reconciliation.py --jurisdiction Shams --fetched-csv data/fetched/shams_scraped_activities.csv --apply"
            ),
            (
                "Backup raw fetched data to Supabase & Local",
                "uv run python -c \"from cli.database_handler import DatabaseHandler; DatabaseHandler().load_from_csv('Shams', 'data/fetched/shams_scraped_activities.csv', 'activities')\""
            ),
        ],
        db_table="activities",
    ),
    
    "spc": ScraperConfig(
        id="spc",
        name="SPC",
        description="SPC Free Zone Activities (pagination with Next button)",
        url="https://www.spcfz.ae/business-activities/",
        output_csv="data/fetched/spc_scraped_activities.csv",
        raw_output_csv="data/output/spc_scraped_raw_rows.csv",
        commands=[
            (
                "Extract activities from SPC",
                "uv run python scripts/scrape_spc.py"
            ),
            (
                "Load consolidated data (Base for reconciliation)",
                "uv run python scripts/load_consolidated.py --jurisdiction SPC"
            ),
            (
                "Run reconciliation (Dry-run - reports only)",
                "uv run python scripts/run_reconciliation.py --jurisdiction SPC --fetched-csv data/fetched/spc_scraped_activities.csv"
            ),
            (
                "Run reconciliation (Apply - saves to Supabase)",
                "uv run python scripts/run_reconciliation.py --jurisdiction SPC --fetched-csv data/fetched/spc_scraped_activities.csv --apply"
            ),
            (
                "Backup raw fetched data to Supabase & Local",
                "uv run python -c \"from cli.database_handler import DatabaseHandler; DatabaseHandler().load_from_csv('SPC', 'data/fetched/spc_scraped_activities.csv', 'activities')\""
            ),
        ],
        db_table="activities",
    ),
    
    "ifza": ScraperConfig(
        id="ifza",
        name="IFZA",
        description="IFZA (International Free Zone Authority) Activities (pagination with Next button)",
        url="https://activities.ifza.com/",
        output_csv="data/fetched/ifza_scraped_activities.csv",
        raw_output_csv="data/output/ifza_scraped_raw_rows.csv",
        commands=[
            (
                "Extract activities from IFZA",
                "uv run python scripts/scrape_ifza.py"
            ),
            (
                "Load consolidated data (Base for reconciliation)",
                "uv run python scripts/load_consolidated.py --jurisdiction IFZA"
            ),
            (
                "Run reconciliation (Dry-run - reports only)",
                "uv run python scripts/run_reconciliation.py --jurisdiction IFZA --fetched-csv data/fetched/ifza_scraped_activities.csv"
            ),
            (
                "Run reconciliation (Apply - saves to Supabase)",
                "uv run python scripts/run_reconciliation.py --jurisdiction IFZA --fetched-csv data/fetched/ifza_scraped_activities.csv --apply"
            ),
            (
                "Backup raw fetched data to Supabase & Local",
                "uv run python -c \"from cli.database_handler import DatabaseHandler; DatabaseHandler().load_from_csv('IFZA', 'data/fetched/ifza_scraped_activities.csv', 'activities')\""
            ),
        ],
        db_table="activities",
    ),
    "rakez": ScraperConfig(
        id="rakez",
        name="RAKEZ",
        description="RAKEZ Activities (pagination with Next button and modal details)",
        url="https://rakez.com/en/start-a-business/license-activity-list",
        output_csv="data/fetched/rakez_scraped_activities.csv",
        raw_output_csv="data/output/rakez_scraped_raw_rows.csv",
        commands=[
            (
                "Extract activities from RAKEZ",
                "uv run python scripts/scrape_rakez.py"
            ),
            (
                "Load consolidated data (Base for reconciliation)",
                "uv run python scripts/load_consolidated.py --jurisdiction RAKEZ"
            ),
            (
                "Run reconciliation (Dry-run - reports only)",
                "uv run python scripts/run_reconciliation.py --jurisdiction RAKEZ --fetched-csv data/fetched/rakez_scraped_activities.csv"
            ),
            (
                "Run reconciliation (Apply - saves to Supabase)",
                "uv run python scripts/run_reconciliation.py --jurisdiction RAKEZ --fetched-csv data/fetched/rakez_scraped_activities.csv --apply"
            ),
            (
                "Backup raw fetched data to Supabase & Local",
                "uv run python -c \"from cli.database_handler import DatabaseHandler; DatabaseHandler().load_from_csv('RAKEZ', 'data/fetched/rakez_scraped_activities.csv', 'activities')\""
            ),
        ],
        db_table="activities",
    ),
}


def get_scraper_by_id(scraper_id: str) -> ScraperConfig:
    """Get a scraper configuration by ID."""
    if scraper_id not in SCRAPERS:
        raise ValueError(f"Scraper '{scraper_id}' not found. Available: {list(SCRAPERS.keys())}")
    return SCRAPERS[scraper_id]


def list_scrapers() -> List[ScraperConfig]:
    """Get list of all scrapers."""
    return list(SCRAPERS.values())
