"""Database handler for storing scraped activities."""

import pandas as pd
from pathlib import Path
from loguru import logger
from typing import Optional
import json
from datetime import datetime
import sys

# Add src to sys.path to allow importing activity_sync
sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from activity_sync.settings import Settings
from activity_sync.supabase_repository import SupabaseRepository


class DatabaseHandler:
    """Handles database operations for scraped activities."""
    
    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize database handler.
        
        Args:
            db_path: Path to database directory. Defaults to data/database/
        """
        self.db_path = db_path or Path.cwd() / "data" / "database"
        self.db_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize Supabase repository
        try:
            self.settings = Settings.from_env()
            self.repository = SupabaseRepository(self.settings)
            logger.info("Supabase repository initialized in DatabaseHandler")
        except Exception as e:
            logger.warning(f"Failed to initialize Supabase repository: {e}")
            self.repository = None

    def load_from_csv(
        self,
        jurisdiction: str,
        csv_path: str,
        table_name: str = "activities",
    ) -> dict:
        """
        Load activities from CSV into database (Supabase and local JSONL).
        
        Args:
            jurisdiction: Jurisdiction name (ANCFZ, Ajman, etc.)
            csv_path: Path to CSV file
            table_name: Target table name
            
        Returns:
            Dictionary with loading statistics
        """
        csv_file = Path(csv_path)
        
        if not csv_file.exists():
            logger.error(f"CSV file not found: {csv_path}")
            raise FileNotFoundError(f"CSV file not found: {csv_path}")
        
        try:
            logger.info(f"Loading {jurisdiction} data from {csv_path}")
            
            # Read CSV
            df = pd.read_csv(csv_file, encoding="utf-8-sig")
            
            logger.info(f"Read {len(df)} rows from CSV")
            
            # 1. Save to Supabase (fetched_activities table)
            if self.repository:
                try:
                    logger.info(f"Upserting {len(df)} records to Supabase 'fetched_activities' table")
                    # Convert DataFrame to list of dicts for Supabase
                    records = df.to_dict("records")
                    # Ensure jurisdiction is present in each record
                    for record in records:
                        if "jurisdiction" not in record or not record["jurisdiction"]:
                            record["jurisdiction"] = jurisdiction
                    
                    self.repository.upsert_fetched_activities(records)
                    logger.success(f"Successfully upserted {len(df)} records to Supabase")
                except Exception as e:
                    logger.error(f"Failed to upsert to Supabase: {e}")
            else:
                logger.warning("Supabase repository not available, skipping Supabase upload")
            
            # 2. Save to local database format (JSON Lines) as backup
            db_file = self.db_path / f"{table_name}_{jurisdiction.lower()}.jsonl"
            
            stats = self._save_to_database(df, db_file, jurisdiction)
            
            logger.success(f"Successfully loaded {stats['saved']} records to local {db_file}")
            
            return stats
        
        except Exception as e:
            logger.error(f"Failed to load data: {e}")
            raise
    
    def _save_to_database(
        self,
        df: pd.DataFrame,
        db_file: Path,
        jurisdiction: str,
    ) -> dict:
        """Save DataFrame to database (JSONL format)."""
        stats = {
            "total_rows": len(df),
            "saved": 0,
            "skipped": 0,
            "errors": 0,
            "timestamp": datetime.now().isoformat(),
            "jurisdiction": jurisdiction,
        }
        
        with open(db_file, "w", encoding="utf-8") as f:
            for idx, row in df.iterrows():
                try:
                    record = {
                        "id": f"{jurisdiction.lower()}_{idx}",
                        "jurisdiction": jurisdiction,
                        "timestamp": datetime.now().isoformat(),
                        **row.to_dict(),
                    }
                    
                    # Handle NaN values
                    record = {k: (None if pd.isna(v) else v) for k, v in record.items()}
                    
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
                    stats["saved"] += 1
                
                except Exception as e:
                    logger.warning(f"Failed to save row {idx}: {e}")
                    stats["errors"] += 1
        
        stats["db_file"] = str(db_file)
        
        return stats
    
    def get_statistics(self, jurisdiction: str = None) -> dict:
        """Get statistics about stored data (Local and Supabase)."""
        stats = {}
        
        # 1. Local JSONL statistics
        db_files = list(self.db_path.glob("*.jsonl"))
        
        for db_file in db_files:
            if jurisdiction and jurisdiction.lower() not in db_file.name.lower():
                continue
            
            try:
                with open(db_file, "r", encoding="utf-8") as f:
                    count = sum(1 for _ in f)
                    stats[f"Local: {db_file.name}"] = {
                        "file": str(db_file),
                        "records": count,
                        "location": "Local",
                    }
            except Exception as e:
                logger.warning(f"Failed to read local {db_file}: {e}")
        
        # 2. Supabase statistics
        if self.repository:
            try:
                # Get counts from Supabase tables
                for table in ["activities", "fetched_activities", "reconciliation_results"]:
                    query = self.repository.client.table(table).select("*", count="exact")
                    if jurisdiction:
                        query = query.ilike("jurisdiction", jurisdiction)
                    
                    response = query.limit(0).execute()
                    count = response.count if hasattr(response, 'count') else 0
                    
                    stats[f"Supabase: {table}"] = {
                        "table": table,
                        "records": count,
                        "location": "Supabase",
                    }
            except Exception as e:
                logger.warning(f"Failed to fetch Supabase statistics: {e}")
        
        return stats
    
    def export_to_csv(
        self,
        jurisdiction: str,
        output_path: str,
        table_name: str = "activities",
    ) -> str:
        """Export database records to CSV."""
        db_file = self.db_path / f"{table_name}_{jurisdiction.lower()}.jsonl"
        
        if not db_file.exists():
            logger.error(f"Database file not found: {db_file}")
            raise FileNotFoundError(f"Database file not found: {db_file}")
        
        try:
            records = []
            with open(db_file, "r", encoding="utf-8") as f:
                for line in f:
                    records.append(json.loads(line))
            
            df = pd.DataFrame(records)
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            df.to_csv(output_file, index=False, encoding="utf-8-sig")
            
            logger.success(f"Exported {len(df)} records to {output_path}")
            
            return str(output_file)
        
        except Exception as e:
            logger.error(f"Failed to export data: {e}")
            raise
