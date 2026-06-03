"""
IFZA (International Free Zone Authority) Activities Scraper

Website: https://activities.ifza.com/
Structure: Multiple pages with HTML table (pagination with Next button)
Extraction: JavaScript evaluation to extract table rows
Pagination: Click Next button until disabled or all data fetched
"""

from playwright.sync_api import sync_playwright
import pandas as pd
from loguru import logger
from typing import List
from .text_utils import normalize_activity_name
from .settings import Settings
import time


class IFZAScraper:
    """Scraper for IFZA business activities"""

    def __init__(self, settings: Settings = None):
        self.settings = settings or Settings.from_env()
        self.url = self.settings.ifza_url
        self.browser = None
        self.page = None
        self.all_rows = []

    def open_page(self, headed: bool = False) -> None:
        """Open the IFZA URL in browser"""
        logger.info(f"Opening IFZA URL: {self.url}")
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
        logger.debug("Extracting rows from current page table...")

        script = """
        () => {
            const rows = [];
            const table = document.querySelector('table');
            if (!table) return [];

            // Get all rows from table
            const tr_elements = table.querySelectorAll('tr');

            tr_elements.forEach((tr, index) => {
                const cells = tr.querySelectorAll('td');
                if (cells.length < 3) return;

                const row_data = {};
                cells.forEach((cell, idx) => {
                    const text = cell.innerText.trim();
                    // Map columns based on IFZA table structure:
                    // 0: Code, 1: Name, 2: Description, 3: Type/Category, 4: When, 5: Notes, 6: Status, 7: Third Party
                    if (idx === 0) row_data['code'] = text;
                    if (idx === 1) row_data['activity_name'] = text;
                    if (idx === 2) row_data['description'] = text;
                    if (idx === 3) row_data['category'] = text;
                    if (idx === 4) row_data['when'] = text;
                    if (idx === 5) row_data['notes'] = text;
                    if (idx === 6) row_data['status'] = text;
                    if (idx === 7) row_data['third_party'] = text;
                });

                if (row_data['code'] && row_data['activity_name'] && row_data['code'] !== 'Activity Code') {
                    rows.push(row_data);
                }
            });

            return rows;
        }
        """

        try:
            rows = self.page.evaluate(script)
            logger.debug(f"Extracted {len(rows)} rows from current page")
            return rows
        except Exception as e:
            logger.error(f"Error extracting rows: {e}")
            return []

    def check_next_button_exists(self) -> bool:
        """Check if Next button exists and is enabled"""
        try:
            # Look for various Next button patterns
            next_button = self.page.query_selector("button:has-text('Next')")
            if not next_button:
                next_button = self.page.query_selector("a:has-text('Next')")
            if not next_button:
                next_button = self.page.query_selector("[aria-label*='next'], [aria-label*='Next']")
            if not next_button:
                next_button = self.page.query_selector(".next-button, .pagination .next")

            if next_button:
                is_disabled = next_button.get_attribute("disabled") or next_button.get_attribute("aria-disabled")
                is_enabled = not is_disabled and next_button.is_visible()
                logger.debug(f"Next button found, enabled: {is_enabled}")
                return is_enabled
            return False
        except Exception as e:
            logger.debug(f"Error checking next button: {e}")
            return False

    def click_next_button(self) -> bool:
        """Click the Next button to go to next page"""
        try:
            next_button = self.page.query_selector("button:has-text('Next')")
            if not next_button:
                next_button = self.page.query_selector("a:has-text('Next')")
            if not next_button:
                next_button = self.page.query_selector("[aria-label*='next'], [aria-label*='Next']")
            if not next_button:
                next_button = self.page.query_selector(".next-button, .pagination .next")

            if next_button and next_button.is_enabled():
                logger.info("Clicking Next button...")
                next_button.click()
                # Wait for new content to load
                self.page.wait_for_load_state("networkidle")
                time.sleep(1)  # Additional wait for dynamic content
                return True
            return False
        except Exception as e:
            logger.error(f"Error clicking next button: {e}")
            return False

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
                'jurisdiction': 'IFZA',
                'source_type': 'web_scrape',
                'official_code': code,
                'activity_name': activity_name,
                'activity_name_normalized': normalize_activity_name(activity_name),
                'official_category': row.get('category', ''),
                'official_status': row.get('status'),
                'official_risk_rating': None,
                'official_industry_risk': None,
                'official_dnfbp': None,
                'official_third_party': row.get('third_party'),
                'official_when': row.get('when'),
                'official_notes': f"{row.get('description', '')}\nNotes: {row.get('notes', '')}",
                'raw_payload': row,
            }

            normalized_rows.append(normalized_row)

        logger.info(f"Normalized {len(normalized_rows)} unique activities")
        return normalized_rows

    def scrape_all_pages(self, headed: bool = False, max_pages: int = None) -> List[dict]:
        """Scrape all pages by clicking Next button until disabled"""
        try:
            self.open_page(headed=headed)

            page_num = 1
            all_rows = []

            while True:
                logger.info(f"Scraping page {page_num}...")

                # Extract rows from current page
                rows = self.extract_rows_from_table()
                all_rows.extend(rows)
                logger.info(f"Page {page_num}: {len(rows)} rows (total: {len(all_rows)})")

                # Check if we should continue
                if max_pages and page_num >= max_pages:
                    logger.info(f"Reached max pages limit ({max_pages})")
                    break

                # Try to click next button
                if not self.check_next_button_exists():
                    logger.info("No more pages available")
                    break

                if not self.click_next_button():
                    logger.info("Could not click next button")
                    break

                page_num += 1

            logger.info(f"Scraping completed: {len(all_rows)} total rows extracted")
            normalized_rows = self.normalize_for_reconciliation(all_rows)
            return normalized_rows

        finally:
            self.close_browser()

    def save_csv(self, normalized_rows: List[dict], output_path: str = None) -> None:
        """Save normalized rows to CSV"""
        if not output_path:
            output_path = self.settings.ifza_output_csv

        logger.info(f"Saving {len(normalized_rows)} rows to {output_path}")

        df = pd.DataFrame(normalized_rows)
        df.to_csv(output_path, index=False)
        logger.info(f"Saved normalized activities to {output_path}")

        # Also save raw rows for debugging
        raw_rows = [row['raw_payload'] for row in normalized_rows]
        raw_output_path = self.settings.ifza_raw_output_csv
        df_raw = pd.DataFrame(raw_rows)
        df_raw.to_csv(raw_output_path, index=False)
        logger.info(f"Saved raw activities to {raw_output_path}")

    def run(self, headed: bool = False, max_pages: int = None) -> None:
        """Run the scraper"""
        logger.info("Starting IFZA scraper")
        self.settings.clear_output_directory()
        try:
            normalized_rows = self.scrape_all_pages(headed=headed, max_pages=max_pages)
            if normalized_rows:
                self.save_csv(normalized_rows)
                logger.info(f"Scraper completed: {len(normalized_rows)} activities extracted")
            else:
                logger.warning("No activities extracted")
        except Exception as e:
            logger.error(f"Scraper failed: {e}", exc_info=True)
            raise


if __name__ == "__main__":
    scraper = IFZAScraper()
    scraper.run()
