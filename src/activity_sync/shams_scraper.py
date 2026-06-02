"""
Shams Free Zone Activities Scraper

Website: https://shamsfz.ae/business-setup/business-activities/
Structure: Single page with HTML table (no pagination)
Extraction: JavaScript evaluation to extract table rows
"""

from playwright.sync_api import sync_playwright
import pandas as pd
from loguru import logger
from typing import List
from .text_utils import normalize_activity_name
from .settings import Settings


class ShamsScraper:
    """Scraper for Shams Free Zone business activities"""

    def __init__(self, settings: Settings = None):
        self.settings = settings or Settings.from_env()
        self.url = self.settings.shams_url
        self.browser = None
        self.page = None
        self.all_rows = []

    def open_page(self, headed: bool = False) -> None:
        """Open the Shams URL in browser"""
        logger.info(f"Opening Shams URL: {self.url}")
        self.browser = sync_playwright().start().chromium.launch(headless=not headed)
        self.page = self.browser.new_page()
        self.page.goto(self.url, wait_until="networkidle")
        logger.info("Page loaded successfully")

    def close_browser(self) -> None:
        """Close browser"""
        if self.browser:
            self.browser.close()
            logger.info("Browser closed")

    def extract_rows_from_table(self) -> List[dict]:
        """Extract table rows using JavaScript evaluation"""
        logger.info("Extracting rows from table...")

        # Use JavaScript to extract all table rows (similar to ANCFZ)
        script = """
        () => {
            const rows = [];
            const table = document.querySelector('table');
            if (!table) return [];

            // Get all tbody rows
            const tbody = table.querySelector('tbody');
            if (!tbody) return [];

            const tr_elements = tbody.querySelectorAll('tr');
            logger.debug(`Found ${tr_elements.length} rows in table`);

            tr_elements.forEach((tr, index) => {
                const cells = tr.querySelectorAll('td');
                if (cells.length === 0) return;

                const row_data = {};
                cells.forEach((cell, idx) => {
                    const text = cell.innerText.trim();
                    // Map columns based on table structure
                    if (idx === 0) row_data['code'] = text;
                    if (idx === 1) row_data['activity_name'] = text;
                    if (idx === 2) row_data['category'] = text;
                    if (idx === 3) row_data['description'] = text;
                });

                if (Object.keys(row_data).length > 0) {
                    rows.push(row_data);
                }
            });

            return rows;
        }
        """

        try:
            rows = self.page.evaluate(script)
            logger.info(f"Extracted {len(rows)} rows from table")
            return rows
        except Exception as e:
            logger.error(f"Error extracting rows: {e}")
            return []

    def normalize_for_reconciliation(self, rows: List[dict]) -> List[dict]:
        """Normalize rows for reconciliation"""
        logger.info(f"Normalizing {len(rows)} rows")

        normalized_rows = []
        seen_activities = set()

        for idx, row in enumerate(rows):
            # Deduplicate by code + name
            code = row.get('code', '').strip()
            activity_name = row.get('activity_name', '').strip()
            activity_hash = f"{code}|{activity_name}"

            if activity_hash in seen_activities:
                logger.debug(f"Duplicate: {activity_name}")
                continue

            seen_activities.add(activity_hash)

            normalized_row = {
                'jurisdiction': 'Shams',
                'source_type': 'web_scrape',
                'official_code': code,
                'activity_name': activity_name,
                'activity_name_normalized': normalize_activity_name(activity_name),
                'official_category': row.get('category', ''),
                'official_status': None,
                'official_risk_rating': None,
                'official_industry_risk': None,
                'official_dnfbp': None,
                'official_third_party': None,
                'official_when': None,
                'official_notes': row.get('description', ''),
                'raw_payload': row,
            }

            normalized_rows.append(normalized_row)

        logger.info(f"Normalized {len(normalized_rows)} unique activities")
        return normalized_rows

    def scrape_all_pages(self, headed: bool = False) -> List[dict]:
        """Scrape all pages (only one page for Shams)"""
        try:
            self.open_page(headed=headed)
            rows = self.extract_rows_from_table()
            normalized_rows = self.normalize_for_reconciliation(rows)
            return normalized_rows
        finally:
            self.close_browser()

    def save_csv(self, normalized_rows: List[dict], output_path: str = None) -> None:
        """Save normalized rows to CSV"""
        if not output_path:
            output_path = self.settings.shams_output_csv

        logger.info(f"Saving {len(normalized_rows)} rows to {output_path}")

        df = pd.DataFrame(normalized_rows)
        df.to_csv(output_path, index=False)
        logger.info(f"Saved normalized activities to {output_path}")

        # Also save raw rows for debugging
        raw_rows = [row['raw_payload'] for row in normalized_rows]
        raw_output_path = self.settings.shams_raw_output_csv
        df_raw = pd.DataFrame(raw_rows)
        df_raw.to_csv(raw_output_path, index=False)
        logger.info(f"Saved raw activities to {raw_output_path}")

    def run(self, headed: bool = False) -> None:
        """Run the scraper"""
        logger.info("Starting Shams scraper")
        try:
            normalized_rows = self.scrape_all_pages(headed=headed)
            if normalized_rows:
                self.save_csv(normalized_rows)
                logger.info(f"Scraper completed: {len(normalized_rows)} activities extracted")
            else:
                logger.warning("No activities extracted")
        except Exception as e:
            logger.error(f"Scraper failed: {e}", exc_info=True)
            raise


if __name__ == "__main__":
    scraper = ShamsScraper()
    scraper.run()
