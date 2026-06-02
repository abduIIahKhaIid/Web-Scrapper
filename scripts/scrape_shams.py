#!/usr/bin/env python
"""
Shams Free Zone Scraper Entry Script

Usage:
  python scripts/scrape_shams.py                    # Run with default settings
  python scripts/scrape_shams.py --headed          # Show browser window
  python scripts/scrape_shams.py --url "https://..." # Custom URL
"""

from pathlib import Path
import argparse
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from loguru import logger

from activity_sync.shams_scraper import ShamsScraper
from activity_sync.settings import Settings


def main():
    parser = argparse.ArgumentParser(description="Scrape Shams Free Zone activities")
    parser.add_argument("--url", help="Custom URL to scrape", default=None)
    parser.add_argument("--headed", action="store_true", help="Show browser window")

    args = parser.parse_args()

    settings = Settings.from_env()
    logger.add(settings.logs_dir / "scrape_shams.log", rotation="1 MB", retention=5)

    scraper = ShamsScraper(settings=settings)

    # Override URL if provided
    if args.url:
        scraper.url = args.url
        logger.info(f"Using custom URL: {args.url}")

    scraper.run(headed=args.headed)


if __name__ == "__main__":
    main()
