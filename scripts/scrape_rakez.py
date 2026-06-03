from pathlib import Path
import sys
import argparse

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from loguru import logger
from activity_sync.rakez_scraper import RakezScraper
from activity_sync.settings import Settings


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", help="RAKEZ activities URL")
    parser.add_argument("--headed", action="store_true", help="Run browser in headed mode")
    args = parser.parse_args()

    settings = Settings.from_env()
    logger.add(settings.logs_dir / "rakez_scraper.log", rotation="1 MB", retention=5)

    scraper = RakezScraper(settings, url=args.url)
    
    try:
        scraper.run(headless=not args.headed)
        logger.success("RAKEZ scraping completed successfully.")
    except Exception as e:
        logger.error(f"RAKEZ scraper failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
