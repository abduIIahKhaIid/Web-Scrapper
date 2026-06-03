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
        """Extract table rows using scroll-and-collect for virtual table"""
        logger.info("Extracting rows from table using scroll-and-collect...")

        # Check for iframe and switch context if needed
        iframe_element = self.page.query_selector("iframe[src*='zoho']")
        if iframe_element:
            src = iframe_element.get_attribute("src")
            logger.info(f"Found Zoho iframe, navigating directly to: {src}")
            self.page.goto(src, wait_until="networkidle")
            target = self.page
        else:
            target = self.page

        # Wait for Zoho content to load
        try:
            logger.info("Waiting for Zoho table to load...")
            target.wait_for_selector(".wtHolder", timeout=15000)
        except Exception as e:
            logger.warning(f"Timeout waiting for .wtHolder: {e}")

        # Scroll and collect logic
        all_activities = {}
        holder_selector = ".wtHolder"
        
        current_scroll_top = 0
        max_scroll_retries = 3
        retries = 0
        
        logger.info("Starting scroll-and-collect loop...")
        
        while True:
            # Extract currently visible rows
            visible_raw_rows = target.evaluate("""() => {
                const rows = [];
                const trs = document.querySelectorAll('.wtHolder tr');
                trs.forEach(tr => {
                    const cells = tr.querySelectorAll('td');
                    if (cells.length >= 6) {
                        const row_data = Array.from(cells).map(td => td.innerText.trim());
                        rows.push(row_data);
                    }
                });
                return rows;
            }""")
            
            for row in visible_raw_rows:
                # 2: Code, 3: Category, 5: Name, 7: Third Party, 8: When, 9: Notes
                if len(row) >= 6:
                    code = row[2]
                    category = row[3]
                    name = row[5]
                    third_party = row[7] if len(row) > 7 else ""
                    when = row[8] if len(row) > 8 else ""
                    description = row[9] if len(row) > 9 else ""
                    
                    if code and name and code != "Code" and len(code) < 20:
                        activity_key = f"{code}|{name}"
                        if activity_key not in all_activities:
                            all_activities[activity_key] = {
                                'code': code,
                                'category': category,
                                'activity_name': name,
                                'third_party': third_party,
                                'when': when,
                                'description': description
                            }
            
            # Scroll down
            target.evaluate(f"document.querySelector('{holder_selector}').scrollTop += 800")
            # Wait for rows to render
            self.page.wait_for_timeout(600)
            
            new_scroll_top = target.evaluate(f"document.querySelector('{holder_selector}').scrollTop")
            
            if new_scroll_top <= current_scroll_top:
                retries += 1
                if retries >= max_scroll_retries:
                    logger.info("Reached the bottom of the table")
                    break
                logger.debug(f"Scroll didn't move, retry {retries}/{max_scroll_retries}")
                self.page.wait_for_timeout(1000)
            else:
                retries = 0
                current_scroll_top = new_scroll_top
                
            if len(all_activities) % 100 == 0 and len(all_activities) > 0:
                logger.info(f"Collected {len(all_activities)} activities...")

        rows = list(all_activities.values())
        logger.info(f"Extracted a total of {len(rows)} unique activities")
        return rows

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
                'official_third_party': row.get('third_party'),
                'official_when': row.get('when'),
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
        self.settings.clear_output_directory()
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
