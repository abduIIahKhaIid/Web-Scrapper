#!/usr/bin/env python
"""
SPC Free Zone Scraper Entry Script

Usage:
  python scripts/scrape_spc.py                    # Run with default settings
  python scripts/scrape_spc.py --headed          # Show browser window
  python scripts/scrape_spc.py --url "https://..." # Custom URL
  python scripts/scrape_spc.py --max-pages 5     # Limit to 5 pages
"""

from pathlib import Path
import argparse
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from loguru import logger

from activity_sync.spc_scraper import SPCFZScraper
from activity_sync.settings import Settings


def main():
    parser = argparse.ArgumentParser(description="Scrape SPC Free Zone activities")
    parser.add_argument("--url", help="Custom URL to scrape", default=None)
    parser.add_argument("--headed", action="store_true", help="Show browser window")
    parser.add_argument("--max-pages", type=int, help="Maximum pages to scrape", default=None)

    args = parser.parse_args()

    settings = Settings.from_env()
    logger.add(settings.logs_dir / "scrape_spc.log", rotation="1 MB", retention=5)

    scraper = SPCFZScraper(settings=settings)

    # Override URL if provided
    if args.url:
        scraper.url = args.url
        logger.info(f"Using custom URL: {args.url}")

    scraper.run(headed=args.headed, max_pages=args.max_pages)


if __name__ == "__main__":
    main()
