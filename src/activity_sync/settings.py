from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    base_dir: Path

    openai_api_key: str
    openai_embedding_model: str
    embedding_dimensions: int
    openai_tiebreaker_model: str

    supabase_url: str
    supabase_service_role_key: str

    meydan_api_url: str
    meydan_api_key: str
    meydan_bearer_token: str

    ancfz_url: str
    ajman_url: str
    shams_url: str
    spc_url: str
    ifza_url: str
    rakez_url: str

    consolidated_file: Path
    consolidated_sheet_name: str

    fetched_dir: Path
    output_dir: Path
    logs_dir: Path

    # Output CSV paths for new scrapers
    shams_output_csv: Path
    shams_raw_output_csv: Path
    spc_output_csv: Path
    spc_raw_output_csv: Path
    ifza_output_csv: Path
    ifza_raw_output_csv: Path
    rakez_output_csv: Path
    rakez_raw_output_csv: Path

    def clear_output_directory(self) -> None:
        """Deletes all .html, .csv and .png files in the output directory."""
        from loguru import logger
        
        for ext in ["*.html", "*.csv", "*.png"]:
            for file in self.output_dir.glob(ext):
                try:
                    file.unlink()
                    logger.info(f"Deleted old file: {file}")
                except Exception as e:
                    logger.warning(f"Could not delete {file}: {e}")

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv(override=True)

        base_dir = Path(__file__).resolve().parents[2]

        required = {
            "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY", ""),
            "SUPABASE_URL": os.getenv("SUPABASE_URL", ""),
            "SUPABASE_SERVICE_ROLE_KEY": os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""),
        }

        missing = [key for key, value in required.items() if not value]

        if missing:
            raise RuntimeError(f"Missing environment variables: {missing}")

        fetched_dir = base_dir / "data" / "fetched"
        output_dir = base_dir / "data" / "output"
        logs_dir = base_dir / "logs"

        for folder in [fetched_dir, output_dir, logs_dir]:
            folder.mkdir(parents=True, exist_ok=True)

        return cls(
            base_dir=base_dir,
            openai_api_key=required["OPENAI_API_KEY"],
            openai_embedding_model=os.getenv(
                "OPENAI_EMBEDDING_MODEL",
                "text-embedding-3-small",
            ),
            embedding_dimensions=int(os.getenv("EMBEDDING_DIMENSIONS", "1536")),
            openai_tiebreaker_model=os.getenv(
                "OPENAI_TIEBREAKER_MODEL",
                "gpt-4o-mini",
            ),
            supabase_url=required["SUPABASE_URL"],
            supabase_service_role_key=required["SUPABASE_SERVICE_ROLE_KEY"],
            meydan_api_url=os.getenv(
                "MEYDAN_API_URL",
                "https://sb.meydanfz.ae/rest/v1/Activity%20List",
            ),
            meydan_api_key=os.getenv("MEYDAN_API_KEY", ""),
            meydan_bearer_token=os.getenv("MEYDAN_BEARER_TOKEN", ""),
            ancfz_url=os.getenv("ANCFZ_URL", "https://ancfz.ae/business-activities/"),
            ajman_url=os.getenv("AJMAN_URL", ""),
            shams_url=os.getenv("SHAMS_URL", "https://shamsfz.ae/business-setup/business-activities/"),
            spc_url=os.getenv("SPC_URL", "https://www.spcfz.ae/business-activities/"),
            ifza_url=os.getenv("IFZA_URL", "https://activities.ifza.com/"),
            rakez_url=os.getenv("RAKEZ_URL", "https://rakez.com/en/start-a-business/license-activity-list"),
            consolidated_file=base_dir
            / "data"
            / "base"
            / "Consolidated List of Activities.xlsx",
            consolidated_sheet_name=os.getenv("CONSOLIDATED_SHEET_NAME", "Final"),
            fetched_dir=fetched_dir,
            output_dir=output_dir,
            logs_dir=logs_dir,
            shams_output_csv=fetched_dir / "shams_scraped_activities.csv",
            shams_raw_output_csv=output_dir / "shams_scraped_raw_rows.csv",
            spc_output_csv=fetched_dir / "spc_scraped_activities.csv",
            spc_raw_output_csv=output_dir / "spc_scraped_raw_rows.csv",
            ifza_output_csv=fetched_dir / "ifza_scraped_activities.csv",
            ifza_raw_output_csv=output_dir / "ifza_scraped_raw_rows.csv",
            rakez_output_csv=fetched_dir / "rakez_scraped_activities.csv",
            rakez_raw_output_csv=output_dir / "rakez_scraped_raw_rows.csv",
        )
