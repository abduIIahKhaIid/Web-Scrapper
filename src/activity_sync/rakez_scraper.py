from __future__ import annotations

import json
import os
import time
from datetime import datetime
from typing import Any, Dict, List

from pathlib import Path
import pandas as pd
from loguru import logger
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, sync_playwright

from activity_sync.settings import Settings
from activity_sync.text_utils import clean_text, normalize_activity_name, row_hash


class RakezScraper:
    """
    Scrapes all RAKEZ activity table rows.
    Handles pagination and modal popups for descriptions.
    """

    JURISDICTION = "RAKEZ"

    def __init__(self, settings: Settings, url: str | None = None):
        self.settings = settings
        self.url = url or os.getenv("RAKEZ_URL", "https://rakez.com/en/start-a-business/license-activity-list")
        self.debug_files: List[Path] = []

    def open_page(self, page: Page) -> None:
        """Navigate to RAKEZ activities page."""
        logger.info(f"Opening RAKEZ URL: {self.url}")

        page.goto(
            self.url,
            wait_until="domcontentloaded",
            timeout=120000,
        )

        try:
            page.wait_for_load_state("load", timeout=30000)
        except PlaywrightTimeoutError:
            logger.warning("Full load timed out. Continuing because DOM is available.")

        time.sleep(4)

        try:
            page.locator("#dnn_ctr3776_BusinessActivity_gvBusinessActivity").wait_for(
                state="attached",
                timeout=60000,
            )
            logger.success("RAKEZ activity table detected.")
        except PlaywrightTimeoutError:
            logger.warning("Activity table not detected. Scraper will still try.")

    def save_debug_files(self, page: Page, label: str) -> None:
        """Save screenshot and HTML for debugging."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        screenshot_path = self.settings.output_dir / f"rakez_{label}_{timestamp}.png"
        html_path = self.settings.output_dir / f"rakez_{label}_{timestamp}.html"

        try:
            page.screenshot(path=str(screenshot_path), full_page=False)
            logger.info(f"Saved screenshot: {screenshot_path}")
            self.debug_files.append(screenshot_path)
        except Exception as error:
            logger.warning(f"Could not save screenshot: {error}")

        try:
            html_path.write_text(page.content(), encoding="utf-8")
            logger.info(f"Saved HTML: {html_path}")
            self.debug_files.append(html_path)
        except Exception as error:
            logger.warning(f"Could not save HTML: {error}")

    def set_max_records_per_page(self, page: Page) -> None:
        """Sets the 'Records' dropdown to 100 if possible."""
        try:
            dropdown = page.locator("#dnn_ctr3776_BusinessActivity_ddlRecordNoTop")
            if dropdown.count() > 0:
                logger.info("Setting records per page to 100...")
                dropdown.select_option("100")
                page.wait_for_load_state("networkidle")
                time.sleep(3)
        except Exception as e:
            logger.warning(f"Could not set records per page: {e}")

    def extract_rows_from_table(self, page: Page) -> List[Dict[str, Any]]:
        """Extract visible rows from the table, retrieving descriptions directly from the DOM."""
        
        # Get count of rows and extract data in one JS execution for speed and reliability
        rows_data = page.evaluate("""
            () => {
                const table = document.getElementById('dnn_ctr3776_BusinessActivity_gvBusinessActivity');
                if (!table) return [];
                
                const trs = Array.from(table.querySelectorAll('tbody tr')).slice(1); // Skip header
                
                return trs.map((tr, index) => {
                    const cells = tr.querySelectorAll('td');
                    if (cells.length < 6) return null;

                    // The description is actually already in the DOM in a hidden span!
                    // This is much more reliable than clicking 100+ modals per page.
                    const descSpan = tr.querySelector('.Activity_Description span.d-none');
                    const description = descSpan ? descSpan.innerText.trim() : "";

                    return {
                        zone: cells[0].innerText.trim(),
                        activity_code: cells[1].innerText.trim(),
                        activity_name: cells[2].innerText.trim(),
                        license_type: cells[3].innerText.trim(),
                        activity_group: cells[4].innerText.trim(),
                        description: description
                    };
                }).filter(r => r !== null);
            }
        """)

        logger.info(f"Extracted {len(rows_data)} rows from current page directly from DOM.")
        return rows_data

    def click_next_page(self, page: Page) -> bool:
        """Clicks the Next button ('>')."""
        return page.evaluate("""
            () => {
                const nextBtn = Array.from(document.querySelectorAll('.paging-button.page_enabled'))
                    .find(a => a.innerText.trim() === '>');
                
                if (nextBtn) {
                    nextBtn.click();
                    return true;
                }
                return false;
            }
        """)

    def wait_until_table_changes(self, page: Page, old_first_code: str) -> bool:
        """Wait for the first activity code in the table to change."""
        started_at = time.time()
        while time.time() - started_at < 30:
            current_first_code = page.evaluate("""
                () => {
                    const table = document.getElementById('dnn_ctr3776_BusinessActivity_gvBusinessActivity');
                    if (!table) return '';
                    const firstRow = table.querySelectorAll('tbody tr')[1];
                    if (!firstRow) return '';
                    return firstRow.querySelectorAll('td')[1].innerText.trim();
                }
            """)
            if current_first_code and current_first_code != old_first_code:
                return True
            time.sleep(1)
        return False

    def normalize_for_reconciliation(self, raw_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        normalized_rows = []
        for row in raw_rows:
            activity_code = row.get("activity_code", "")
            activity_name = row.get("activity_name", "")
            
            if not activity_name:
                continue

            normalized_rows.append({
                "jurisdiction": self.JURISDICTION,
                "source_type": "web_scrape",
                "official_code": activity_code,
                "activity_name": activity_name,
                "activity_name_normalized": normalize_activity_name(activity_name),
                "official_category": row.get("license_type", ""),
                "official_status": "",
                "official_risk_rating": "",
                "official_industry_risk": "",
                "official_dnfbp": "",
                "official_third_party": "",
                "official_when": "",
                "official_notes": f"Zone: {row.get('zone', '')}\nGroup: {row.get('activity_group', '')}\nDescription: {row.get('description', '')}",
                "raw_payload": json.dumps(row, ensure_ascii=False),
                "source_row_hash": row_hash([self.JURISDICTION, activity_code, activity_name]),
            })
        return normalized_rows

    def scrape_all_pages(self, headless: bool = True) -> List[Dict[str, Any]]:
        collected: Dict[str, Dict[str, Any]] = {}
        page_number = 1

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context(viewport={"width": 1600, "height": 950})
            page = context.new_page()

            try:
                self.open_page(page)
                self.save_debug_files(page, "loaded")
                self.set_max_records_per_page(page)

                while True:
                    logger.info(f"Scraping RAKEZ page {page_number}...")
                    
                    # Get current first code to detect page change
                    first_code = page.evaluate("""
                        () => {
                            const table = document.getElementById('dnn_ctr3776_BusinessActivity_gvBusinessActivity');
                            if (!table) return '';
                            const trs = table.querySelectorAll('tbody tr');
                            if (trs.length < 2) return '';
                            return trs[1].querySelectorAll('td')[1].innerText.trim();
                        }
                    """)

                    current_rows = self.extract_rows_from_table(page)
                    for row in current_rows:
                        code = row.get('activity_code', '')
                        name = row.get('activity_name', '')
                        if code and name:
                            key = f"{code}|{name}".lower()
                            collected[key] = row

                    logger.info(f"Total unique RAKEZ records so far: {len(collected)}")

                    # Pagination: Click '>' (Next)
                    if not self.click_next_page(page):
                        logger.success("No more pages found (Next button disabled or not found).")
                        break
                    
                    logger.info("Clicked Next. Waiting for table to refresh...")
                    if not self.wait_until_table_changes(page, first_code):
                        logger.warning("Table did not change after clicking Next within 30s. Assuming end of data.")
                        break
                    
                    page_number += 1
                    time.sleep(1) # Extra stability

                self.save_debug_files(page, "after_scrape")

            finally:
                browser.close()

        return list(collected.values())

    def save_csv(self, rows: List[Dict[str, Any]]) -> Path:
        if not rows:
            raise RuntimeError("No RAKEZ rows scraped. Cannot save CSV.")

        normalized_rows = self.normalize_for_reconciliation(rows)
        df = pd.DataFrame(normalized_rows)
        
        output_path = self.settings.fetched_dir / "rakez_scraped_activities.csv"
        raw_output_path = self.settings.output_dir / "rakez_scraped_raw_rows.csv"

        pd.DataFrame(rows).to_csv(raw_output_path, index=False, encoding="utf-8-sig")
        df.to_csv(output_path, index=False, encoding="utf-8-sig")

        logger.success(f"Saved RAKEZ raw CSV: {raw_output_path}")
        logger.success(f"Saved RAKEZ fetched CSV: {output_path}")
        
        return output_path

    def run(self, headless: bool = True) -> Path:
        self.settings.clear_output_directory()
        rows = self.scrape_all_pages(headless=headless)
        path = self.save_csv(rows)

        for debug_file in self.debug_files:
            try:
                if debug_file.exists():
                    debug_file.unlink()
                    logger.info(f"Deleted debug file: {debug_file}")
            except Exception as e:
                logger.warning(f"Could not delete debug file {debug_file}: {e}")

        return path
