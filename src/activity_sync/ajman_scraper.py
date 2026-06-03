from __future__ import annotations

import json
import os
import time
from datetime import datetime
from typing import Any, Dict, List

from anyio import Path
import pandas as pd
from loguru import logger
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, sync_playwright

from activity_sync.settings import Settings
from activity_sync.text_utils import clean_text, normalize_activity_name, row_hash


class AjmanScraper:
    """
    Scrapes all Ajman paginated activity table rows.

    It does NOT use a fixed page limit.
    It continues until the Next button is disabled/not found,
    or until page data stops changing.
    """

    JURISDICTION = "Ajman"

    def __init__(self, settings: Settings, url: str | None = None):
        self.settings = settings
        self.url = url or os.getenv("AJMAN_URL", "")
        self.debug_files: List[Path] = []

        if not self.url:
            raise RuntimeError(
                "Ajman URL is missing. Add AJMAN_URL in .env or pass --url."
            )

    def dismiss_possible_popups(self, page: Page) -> None:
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
        logger.info(f"Opening Ajman URL: {self.url}")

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
            page.locator("text=Activity Name").first.wait_for(
                state="attached",
                timeout=60000,
            )
            logger.success("Ajman activity table detected.")
        except PlaywrightTimeoutError:
            logger.warning("Activity table header not detected. Scraper will still try.")

    def save_debug_files(self, page: Page, label: str) -> None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        screenshot_path = self.settings.output_dir / f"ajman_{label}_{timestamp}.png"
        html_path = self.settings.output_dir / f"ajman_{label}_{timestamp}.html"

        try:
            page.screenshot(path=str(screenshot_path), full_page=True)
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

    def extract_rows_from_table(self, page: Page) -> List[Dict[str, Any]]:
        rows = page.evaluate(
            """
            () => {
                function clean(text) {
                    return (text || "").replace(/\\s+/g, " ").trim();
                }

                const tables = Array.from(document.querySelectorAll("table"));
                let targetTable = null;

                for (const table of tables) {
                    const text = clean(table.innerText).toLowerCase();

                    if (
                        text.includes("activity name") &&
                        text.includes("activity number")
                    ) {
                        targetTable = table;
                        break;
                    }
                }

                if (!targetTable) {
                    return [];
                }

                const bodyRows = Array.from(
                    targetTable.querySelectorAll("tbody tr")
                );

                const output = [];

                for (const tr of bodyRows) {
                    const cells = Array.from(tr.querySelectorAll("td"))
                        .map(td => clean(td.innerText));

                    if (cells.length < 4) continue;

                    output.push({
                        activity_number: cells[0] || "",
                        isic_code: cells[1] || "",
                        license_type: cells[2] || "",
                        activity_name: cells[3] || "",
                        description: cells[4] || ""
                    });
                }

                return output;
            }
            """
        )

        parsed: List[Dict[str, Any]] = []

        for row in rows:
            activity_number = clean_text(row.get("activity_number", ""))
            isic_code = clean_text(row.get("isic_code", ""))
            license_type = clean_text(row.get("license_type", ""))
            activity_name = clean_text(row.get("activity_name", ""))
            description = clean_text(row.get("description", ""))

            if not activity_name:
                continue

            parsed.append(
                {
                    "activity_number": activity_number,
                    "isic_code": isic_code,
                    "license_type": license_type,
                    "activity_name": activity_name,
                    "description": description,
                }
            )

        return parsed

    def get_page_signature(self, rows: List[Dict[str, Any]]) -> str:
        """
        Signature helps detect if the table changed after clicking Next.
        """
        if not rows:
            return ""

        first = rows[0]
        last = rows[-1]

        return (
            f"{first.get('activity_number', '')}|"
            f"{first.get('activity_name', '')}|"
            f"{last.get('activity_number', '')}|"
            f"{last.get('activity_name', '')}"
        )

    def click_next_page(self, page: Page) -> bool:
        """
        Clicks the single next-page button.

        Screenshot has:
        « ‹ 1 2 3 4 5 ... 169 › »

        This clicks › / Next, not ».
        """
        return bool(
            page.evaluate(
                """
                () => {
                    function isVisible(el) {
                        const rect = el.getBoundingClientRect();
                        const style = window.getComputedStyle(el);

                        return (
                            rect.width > 0 &&
                            rect.height > 0 &&
                            style.visibility !== "hidden" &&
                            style.display !== "none"
                        );
                    }

                    function isDisabled(el) {
                        const cls = (el.className || "").toString().toLowerCase();

                        return (
                            el.disabled ||
                            el.getAttribute("aria-disabled") === "true" ||
                            cls.includes("disabled")
                        );
                    }

                    const candidates = Array.from(
                        document.querySelectorAll("button, a, [role='button'], li")
                    );

                    const nextLabels = ["›", ">", "Next", "next"];

                    for (const label of nextLabels) {
                        for (const el of candidates) {
                            const text = (el.innerText || el.textContent || "").trim();

                            if (text !== label) continue;
                            if (!isVisible(el)) continue;
                            if (isDisabled(el)) continue;

                            el.click();
                            return true;
                        }
                    }

                    return false;
                }
                """
            )
        )

    def wait_until_table_changes(
        self,
        page: Page,
        old_signature: str,
        timeout_seconds: int = 20,
    ) -> bool:
        started_at = time.time()

        while time.time() - started_at < timeout_seconds:
            rows = self.extract_rows_from_table(page)
            new_signature = self.get_page_signature(rows)

            if new_signature and new_signature != old_signature:
                return True

            time.sleep(0.5)

        return False

    def normalize_for_reconciliation(
        self,
        raw_rows: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        normalized_rows: List[Dict[str, Any]] = []

        for row in raw_rows:
            activity_number = clean_text(row.get("activity_number", ""))
            isic_code = clean_text(row.get("isic_code", ""))
            license_type = clean_text(row.get("license_type", ""))
            activity_name = clean_text(row.get("activity_name", ""))
            description = clean_text(row.get("description", ""))

            if not activity_name:
                continue

            normalized_rows.append(
                {
                    "jurisdiction": self.JURISDICTION,
                    "source_type": "web_scrape",

                    # Ajman official external code
                    "official_code": activity_number,

                    "activity_name": activity_name,
                    "activity_name_normalized": normalize_activity_name(activity_name),

                    "official_category": license_type,
                    "official_status": "",
                    "official_risk_rating": "",
                    "official_industry_risk": "",
                    "official_dnfbp": "",
                    "official_third_party": "",
                    "official_when": "",
                    "official_notes": description,

                    "raw_payload": json.dumps(
                        {
                            "activity_number": activity_number,
                            "isic_code": isic_code,
                            "license_type": license_type,
                            "activity_name": activity_name,
                            "description": description,
                        },
                        ensure_ascii=False,
                    ),

                    "source_row_hash": row_hash(
                        [
                            self.JURISDICTION,
                            "web_scrape",
                            activity_number,
                            isic_code,
                            license_type,
                            activity_name,
                        ]
                    ),
                }
            )

        return normalized_rows

    def scrape_all_pages(
        self,
        headless: bool = True,
        wait_after_click: float = 1.5,
    ) -> List[Dict[str, Any]]:
        collected: Dict[str, Dict[str, Any]] = {}
        seen_page_signatures: set[str] = set()

        page_number = 1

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

                while True:
                    self.dismiss_possible_popups(page)
                    time.sleep(0.5)

                    current_rows = self.extract_rows_from_table(page)
                    current_signature = self.get_page_signature(current_rows)

                    logger.info(
                        f"Ajman page {page_number}: visible rows={len(current_rows)}"
                    )

                    if not current_rows:
                        logger.warning("No rows found on current page. Stopping.")
                        break

                    if current_signature in seen_page_signatures:
                        logger.warning(
                            "Current page signature already seen. "
                            "Stopping to avoid duplicate/infinite loop."
                        )
                        break

                    seen_page_signatures.add(current_signature)

                    for row in current_rows:
                        key = (
                            f"{row.get('activity_number', '')}|"
                            f"{row.get('isic_code', '')}|"
                            f"{row.get('activity_name', '')}"
                        ).lower()

                        collected[key] = row

                    logger.info(f"Total unique Ajman records: {len(collected)}")

                    clicked = self.click_next_page(page)

                    if not clicked:
                        logger.success(
                            "No next button found or next button is disabled. "
                            "All pages scraped."
                        )
                        break

                    time.sleep(wait_after_click)

                    changed = self.wait_until_table_changes(
                        page=page,
                        old_signature=current_signature,
                    )

                    if not changed:
                        logger.success(
                            "Clicked next, but table did not change. "
                            "Assuming last page reached."
                        )
                        break

                    page_number += 1

                self.save_debug_files(page, "after_scrape")

            finally:
                browser.close()

        logger.success(f"Finished scraping Ajman. Total unique rows: {len(collected)}")

        return list(collected.values())

    def save_csv(self, rows: List[Dict[str, Any]]) -> Path:
        if not rows:
            raise RuntimeError("No Ajman rows scraped. Cannot save CSV.")

        normalized_rows = self.normalize_for_reconciliation(rows)

        df = pd.DataFrame(normalized_rows)

        output_path = self.settings.fetched_dir / "ajman_scraped_activities.csv"
        raw_output_path = self.settings.output_dir / "ajman_scraped_raw_rows.csv"

        raw_df = pd.DataFrame(rows)
        raw_df.to_csv(raw_output_path, index=False, encoding="utf-8-sig")

        df.to_csv(output_path, index=False, encoding="utf-8-sig")

        logger.success(f"Saved Ajman raw CSV: {raw_output_path}")
        logger.success(f"Saved Ajman fetched CSV: {output_path}")
        logger.success(f"Total Ajman normalized rows: {len(df)}")

        return output_path

    def run(self, headless: bool = True) -> Path:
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