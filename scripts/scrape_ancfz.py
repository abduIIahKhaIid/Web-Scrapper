from pathlib import Path
import argparse
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from loguru import logger

from activity_sync.ancfz_scraper import AncfzScraper
from activity_sync.settings import Settings


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--url",
        required=False,
        help="ANCFZ activities page URL. If not provided, ANCFZ_URL from .env is used.",
    )

    parser.add_argument(
        "--headed",
        action="store_true",
        help="Run browser in visible mode for debugging.",
    )

    args = parser.parse_args()

    settings = Settings.from_env()
    logger.add(settings.logs_dir / "scrape_ancfz.log", rotation="1 MB", retention=5)

    scraper = AncfzScraper(
        settings=settings,
        url=args.url,
    )

    scraper.run(
        headless=not args.headed,
    )


if __name__ == "__main__":
    main()
