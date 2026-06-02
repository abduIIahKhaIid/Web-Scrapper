from pathlib import Path
import argparse
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from loguru import logger

from activity_sync.ajman_scraper import AjmanScraper
from activity_sync.settings import Settings


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--url",
        required=False,
        help="Ajman activities page URL. If not provided, AJMAN_URL from .env is used.",
    )

    parser.add_argument(
        "--headed",
        action="store_true",
        help="Run browser in visible mode for debugging.",
    )

    args = parser.parse_args()

    settings = Settings.from_env()
    logger.add(settings.logs_dir / "scrape_ajman.log", rotation="1 MB", retention=5)

    scraper = AjmanScraper(
        settings=settings,
        url=args.url,
    )

    scraper.run(
        headless=not args.headed,
    )


if __name__ == "__main__":
    main()