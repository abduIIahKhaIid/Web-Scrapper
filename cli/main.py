"""Main CLI interface for web scraper orchestration."""

import sys
from pathlib import Path
from typing import Optional

from loguru import logger
from cli.scrapers_config import list_scrapers, get_scraper_by_id
from cli.executor import CommandExecutor
from cli.database_handler import DatabaseHandler


class ScraperCLI:
    """Interactive CLI for managing web scrapers."""
    
    def __init__(self, project_root: Optional[Path] = None, verbose: bool = True):
        self.project_root = project_root or Path.cwd()
        self.verbose = verbose
        
        # Setup logging
        log_file = self.project_root / "logs" / "cli.log"
        log_file.parent.mkdir(parents=True, exist_ok=True)
        logger.add(log_file, rotation="1 MB", retention=5)
    
    def display_banner(self) -> None:
        """Display CLI banner."""
        print("\n" + "="*80)
        print("WEB SCRAPER CLI - MULTI-JURISDICTION ACTIVITY SCRAPER")
        print("="*80)
        print("Version: 1.0.0")
        print("Project: Web Scrapper")
        print("="*80 + "\n")
    
    def display_scraper_menu(self) -> int:
        """Display scraper selection menu and get user choice."""
        scrapers = list_scrapers()
        
        print("Available Scrapers:\n")
        for i, scraper in enumerate(scrapers, 1):
            print(f"{i}. {scraper.name}")
            print(f"   Description: {scraper.description}")
            print(f"   URL: {scraper.url}")
            print()
        
        print(f"{len(scrapers) + 1}. View Database Statistics")
        print(f"{len(scrapers) + 2}. Exit")
        print()
        
        while True:
            try:
                choice = input("Select option (number): ").strip()
                choice = int(choice)
                
                if 1 <= choice <= len(scrapers):
                    return choice
                elif choice == len(scrapers) + 1:
                    return -1  # View statistics
                elif choice == len(scrapers) + 2:
                    return 0  # Exit
                else:
                    print(f"Invalid choice. Please select 1-{len(scrapers) + 2}")
            except ValueError:
                print("Invalid input. Please enter a number.")
    
    def show_execution_plan(self, scraper_id: str) -> bool:
        """Show execution plan and ask for confirmation."""
        scraper = get_scraper_by_id(scraper_id)
        
        print("\n" + "="*80)
        print(f"EXECUTION PLAN: {scraper.name}")
        print("="*80)
        print(f"Description: {scraper.description}")
        print(f"URL: {scraper.url}")
        print()
        
        print("Commands to be executed:\n")
        for i, (description, command) in enumerate(scraper.commands, 1):
            print(f"{i}. {description}")
            if self.verbose:
                print(f"   $ {command}")
        
        print("\n" + "="*80)
        print("Output files:")
        print(f"  CSV (normalized): {scraper.output_csv}")
        print(f"  CSV (raw): {scraper.raw_output_csv}")
        print(f"  Database table: {scraper.db_table}")
        print("="*80 + "\n")
        
        response = input("Do you want to proceed? (y/n): ").strip().lower()
        return response == "y"
    
    def run_scraper(self, scraper_id: str) -> dict:
        """Run a scraper and all related commands."""
        try:
            scraper = get_scraper_by_id(scraper_id)
            logger.info(f"Starting scraper: {scraper.name}")
            
            # Create executor
            executor = CommandExecutor(
                verbose=self.verbose,
                project_root=self.project_root,
            )
            
            # Run commands
            results = executor.run_commands(
                commands=scraper.commands,
                ask_before_each=True,
                stop_on_error=False,
            )
            
            logger.info(f"Scraper {scraper.name} completed with {results['success']} successful steps")
            
            return results
        
        except Exception as e:
            logger.error(f"Error running scraper: {e}")
            print(f"\nError: {e}\n", file=sys.stderr)
            return {"error": str(e)}
    
    def show_database_statistics(self) -> None:
        """Display database statistics."""
        db_handler = DatabaseHandler(self.project_root / "data" / "database")
        
        print("\n" + "="*80)
        print("DATABASE STATISTICS")
        print("="*80)
        
        stats = db_handler.get_statistics()
        
        if not stats:
            print("No data found in database.")
        else:
            total_records = 0
            for file_name, file_stats in stats.items():
                print(f"\n{file_name}")
                print(f"  File: {file_stats['file']}")
                print(f"  Records: {file_stats['records']}")
                total_records += file_stats['records']
            
            print(f"\nTotal records: {total_records}")
        
        print("="*80 + "\n")
    
    def run(self) -> None:
        """Run the main CLI loop."""
        self.display_banner()
        
        while True:
            try:
                choice = self.display_scraper_menu()
                
                if choice == 0:
                    print("Exiting CLI. Goodbye!")
                    logger.info("CLI exited by user")
                    break
                
                elif choice == -1:
                    self.show_database_statistics()
                
                else:
                    scrapers = list_scrapers()
                    selected_scraper = scrapers[choice - 1]
                    
                    if self.show_execution_plan(selected_scraper.id):
                        results = self.run_scraper(selected_scraper.id)
                        
                        if "error" not in results:
                            print(f"\n✓ {selected_scraper.name} scraper completed!")
                            print(f"  Successful steps: {results['success']}/{results['total']}")
                            
                            if results['success'] == results['total']:
                                print("  Status: All commands executed successfully!")
                            elif results['failed'] > 0:
                                print(f"  Status: {results['failed']} command(s) failed")
                        else:
                            print(f"\n✗ Error running scraper: {results['error']}")
                    else:
                        print("Scraper execution cancelled.")
            
            except KeyboardInterrupt:
                print("\n\nInterrupted by user.")
                logger.info("CLI interrupted by user")
                break
            
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                print(f"Unexpected error: {e}\n")


def main():
    """Entry point for CLI."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Web Scraper CLI - Multi-Jurisdiction Activity Scraper"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        default=True,
        help="Show verbose output (default: True)"
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress verbose output"
    )
    parser.add_argument(
        "--scraper",
        type=str,
        help="Run specific scraper (ancfz, ajman, meydan)"
    )
    
    args = parser.parse_args()
    
    verbose = not args.quiet
    project_root = Path(__file__).resolve().parents[1]
    
    cli = ScraperCLI(project_root=project_root, verbose=verbose)
    
    if args.scraper:
        # Run specific scraper
        try:
            if cli.show_execution_plan(args.scraper):
                cli.run_scraper(args.scraper)
            else:
                print("Scraper execution cancelled.")
        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)
    else:
        # Interactive menu
        cli.run()


if __name__ == "__main__":
    main()
