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


class AncfzScraper:
    """
    Scrapes all ANCFZ activity table rows from TablePress tables.
    
    No pagination - all data is loaded on a single page.
    Extracts from multiple TablePress tables and combines them.
    """

    JURISDICTION = "ANCFZ"

    def __init__(self, settings: Settings, url: str | None = None):
        self.settings = settings
        self.url = url or settings.ancfz_url or os.getenv("ANCFZ_URL", "")
        self.debug_files: List[Path] = []

        if not self.url:
            raise RuntimeError(
                "ANCFZ URL is missing. Add ANCFZ_URL in .env or pass --url."
            )

    def dismiss_possible_popups(self, page: Page) -> None:
        """Close any popup notifications."""
        selectors = [
            "text=Not for now",
            "button:has-text('Not for now')",
            "text=No thanks",
            "button:has-text('No thanks')",
            "text=Close",
            "button:has-text('Close')",
            "text=Cancel",
            "button:has-text('Cancel')",
            "text=Accept",
            "button:has-text('Accept')",
        ]

        for selector in selectors:
            try:
                locator = page.locator(selector).first

                if locator.count() > 0 and locator.is_visible():
                    locator.click(timeout=2000)
                    logger.info(f"Clicked popup button: {selector}")
                    time.sleep(1)
                    return

            except Exception:
                continue

    def open_page(self, page: Page) -> None:
        """Navigate to ANCFZ business activities page."""
        logger.info(f"Opening ANCFZ URL: {self.url}")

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
        self.dismiss_possible_popups(page)

        try:
            page.locator("text=Activity Code").first.wait_for(
                state="attached",
                timeout=60000,
            )
            logger.success("ANCFZ activity tables detected.")
        except PlaywrightTimeoutError:
            logger.warning("Activity table header not detected. Scraper will still try.")

    def save_debug_files(self, page: Page, label: str) -> None:
        """Save screenshot and HTML for debugging."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        screenshot_path = self.settings.output_dir / f"ancfz_{label}_{timestamp}.png"
        html_path = self.settings.output_dir / f"ancfz_{label}_{timestamp}.html"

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

    def extract_rows_from_tables(self, page: Page) -> List[Dict[str, Any]]:
        """Extract all rows from all TablePress tables on the page."""
        rows = page.evaluate(
            """
            () => {
                function clean(text) {
                    return (text || "").replace(/\\s+/g, " ").trim();
                }

                const tables = Array.from(document.querySelectorAll("table.tablepress"));
                const output = [];

                for (const table of tables) {
                    const tbody = table.querySelector("tbody");
                    
                    if (!tbody) continue;

                    const bodyRows = Array.from(tbody.querySelectorAll("tr"));

                    for (const tr of bodyRows) {
                        const cells = Array.from(tr.querySelectorAll("td"))
                            .map(td => clean(td.innerText));

                        if (cells.length < 3) continue;

                        output.push({
                            category: cells[0] || "",
                            activity_code: cells[1] || "",
                            activity_name: cells[2] || "",
                            description: cells[3] || "",
                            additional_approval: cells[4] || ""
                        });
                    }
                }

                return output;
            }
            """
        )

        parsed: List[Dict[str, Any]] = []

        for row in rows:
            category = clean_text(row.get("category", ""))
            activity_code = clean_text(row.get("activity_code", ""))
            activity_name = clean_text(row.get("activity_name", ""))
            description = clean_text(row.get("description", ""))
            additional_approval = clean_text(row.get("additional_approval", ""))

            if not activity_name:
                continue

            parsed.append(
                {
                    "category": category,
                    "activity_code": activity_code,
                    "activity_name": activity_name,
                    "description": description,
                    "additional_approval": additional_approval,
                }
            )

        return parsed

    def normalize_for_reconciliation(
        self,
        raw_rows: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Convert raw scraped rows to normalized format for reconciliation."""
        normalized_rows: List[Dict[str, Any]] = []

        for row in raw_rows:
            category = clean_text(row.get("category", ""))
            activity_code = clean_text(row.get("activity_code", ""))
            activity_name = clean_text(row.get("activity_name", ""))
            description = clean_text(row.get("description", ""))
            additional_approval = clean_text(row.get("additional_approval", ""))

            if not activity_name:
                continue

            normalized_rows.append(
                {
                    "jurisdiction": self.JURISDICTION,
                    "source_type": "web_scrape",

                    # ANCFZ official external code
                    "official_code": activity_code,

                    "activity_name": activity_name,
                    "activity_name_normalized": normalize_activity_name(activity_name),

                    "official_category": category,
                    "official_status": "",
                    "official_risk_rating": "",
                    "official_industry_risk": "",
                    "official_dnfbp": "",
                    "official_third_party": "",
                    "official_when": "",
                    "official_notes": description,

                    "raw_payload": json.dumps(
                        {
                            "category": category,
                            "activity_code": activity_code,
                            "activity_name": activity_name,
                            "description": description,
                            "additional_approval": additional_approval,
                        },
                        ensure_ascii=False,
                    ),

                    "source_row_hash": row_hash(
                        [
                            self.JURISDICTION,
                            "web_scrape",
                            activity_code,
                            activity_name,
                            category,
                        ]
                    ),
                }
            )

        return normalized_rows

    def scrape_all_pages(
        self,
        headless: bool = True,
    ) -> List[Dict[str, Any]]:
        """Scrape all ANCFZ activities from TablePress tables."""
        collected: Dict[str, Dict[str, Any]] = {}

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=headless,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ],
            )

            context = browser.new_context(
                viewport={"width": 1600, "height": 950},
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            )

            page = context.new_page()
            page.set_default_timeout(30000)

            try:
                self.open_page(page)
                self.save_debug_files(page, "loaded")

                # No pagination - extract all rows at once
                self.dismiss_possible_popups(page)
                time.sleep(0.5)

                current_rows = self.extract_rows_from_tables(page)

                logger.info(f"ANCFZ extracted rows: {len(current_rows)}")

                if not current_rows:
                    logger.warning("No rows found on ANCFZ page.")
                    return []

                # Deduplicate rows
                for row in current_rows:
                    key = (
                        f"{row.get('activity_code', '')}|"
                        f"{row.get('activity_name', '')}"
                    ).lower()

                    collected[key] = row

                logger.info(f"Total unique ANCFZ records: {len(collected)}")

                self.save_debug_files(page, "after_scrape")

            finally:
                browser.close()

        logger.success(f"Finished scraping ANCFZ. Total unique rows: {len(collected)}")

        return list(collected.values())

    def save_csv(self, rows: List[Dict[str, Any]]) -> Path:
        """Save raw and normalized rows to CSV files."""
        if not rows:
            raise RuntimeError("No ANCFZ rows scraped. Cannot save CSV.")

        normalized_rows = self.normalize_for_reconciliation(rows)

        df = pd.DataFrame(normalized_rows)

        output_path = self.settings.fetched_dir / "ancfz_scraped_activities.csv"
        raw_output_path = self.settings.output_dir / "ancfz_scraped_raw_rows.csv"

        raw_df = pd.DataFrame(rows)
        raw_df.to_csv(raw_output_path, index=False, encoding="utf-8-sig")

        df.to_csv(output_path, index=False, encoding="utf-8-sig")

        logger.success(f"Saved ANCFZ raw CSV: {raw_output_path}")
        logger.success(f"Saved ANCFZ fetched CSV: {output_path}")
        logger.success(f"Total ANCFZ normalized rows: {len(df)}")

        return output_path

    def run(self, headless: bool = True) -> Path:
        """Execute the scraping process."""
        self.settings.clear_output_directory()
        rows = self.scrape_all_pages(headless=headless)
        path = self.save_csv(rows)

        # Delete debug files after successful CSV save
        for debug_file in self.debug_files:
            try:
                if debug_file.exists():
                    debug_file.unlink()
                    logger.info(f"Deleted debug file: {debug_file}")
            except Exception as e:
                logger.warning(f"Could not delete debug file {debug_file}: {e}")

        return path
