"""Command executor with verbose output and step-by-step confirmation."""

import subprocess
import sys
from typing import List, Tuple
from pathlib import Path
from loguru import logger


class CommandExecutor:
    """Executes commands with verbose output and confirmation prompts."""
    
    def __init__(self, verbose: bool = True, project_root: Path = None):
        self.verbose = verbose
        self.project_root = project_root or Path.cwd()
        
        # Setup logger
        self.log_file = self.project_root / "logs" / "cli_executor.log"
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        logger.add(self.log_file, rotation="1 MB", retention=5)
    
    def run_commands(
        self,
        commands: List[Tuple[str, str]],
        ask_before_each: bool = True,
        stop_on_error: bool = False,
    ) -> dict:
        """
        Execute commands with optional confirmation prompts.
        
        Args:
            commands: List of (description, command) tuples
            ask_before_each: Ask confirmation before each command
            stop_on_error: Stop execution if a command fails
            
        Returns:
            Dictionary with execution results
        """
        results = {
            "total": len(commands),
            "success": 0,
            "failed": 0,
            "skipped": 0,
            "details": [],
        }
        
        print("\n" + "="*80)
        print("EXECUTION PLAN")
        print("="*80)
        
        for i, (description, command) in enumerate(commands, 1):
            print(f"\n{i}. {description}")
            print(f"   Command: {command}")
        
        print("\n" + "="*80 + "\n")
        
        # Ask for overall confirmation
        response = input("Execute all commands? (y/n): ").strip().lower()
        if response != "y":
            print("Execution cancelled.")
            return results
        
        # Execute each command
        for i, (description, command) in enumerate(commands, 1):
            print(f"\n{'='*80}")
            print(f"STEP {i}/{len(commands)}: {description}")
            print(f"{'='*80}")
            
            if ask_before_each:
                response = input("\nRun this command? (y/n): ").strip().lower()
                if response != "y":
                    print(f"⊘ Skipped: {description}")
                    results["skipped"] += 1
                    results["details"].append({
                        "step": i,
                        "description": description,
                        "status": "skipped",
                        "command": command,
                    })
                    continue
            
            success = self._execute_command(command)
            
            if success:
                results["success"] += 1
                print(f"\n✓ Success: {description}")
                results["details"].append({
                    "step": i,
                    "description": description,
                    "status": "success",
                    "command": command,
                })
                logger.success(f"Step {i}: {description} - SUCCESS")
            else:
                results["failed"] += 1
                print(f"\n✗ Failed: {description}")
                results["details"].append({
                    "step": i,
                    "description": description,
                    "status": "failed",
                    "command": command,
                })
                logger.error(f"Step {i}: {description} - FAILED")
                
                if stop_on_error:
                    print("\nExecution stopped due to error.")
                    break
            
            if i < len(commands):
                response = input("\nContinue to next command? (y/n): ").strip().lower()
                if response != "y":
                    print("Execution paused.")
                    break
        
        # Print summary
        self._print_summary(results)
        
        return results
    
    def _execute_command(self, command: str) -> bool:
        """Execute a single command and return success status."""
        try:
            if self.verbose:
                print(f"\n$ {command}\n")
            
            result = subprocess.run(
                command,
                shell=True,
                cwd=str(self.project_root),
                capture_output=not self.verbose,
                text=True,
            )
            
            if not self.verbose and result.stdout:
                print(result.stdout)
            
            if result.returncode != 0:
                if not self.verbose and result.stderr:
                    print(f"Error output:\n{result.stderr}", file=sys.stderr)
                return False
            
            return True
        
        except Exception as e:
            print(f"Exception running command: {e}", file=sys.stderr)
            logger.error(f"Exception: {e}")
            return False
    
    def _print_summary(self, results: dict) -> None:
        """Print execution summary."""
        print("\n" + "="*80)
        print("EXECUTION SUMMARY")
        print("="*80)
        print(f"Total commands: {results['total']}")
        print(f"✓ Success: {results['success']}")
        print(f"✗ Failed: {results['failed']}")
        print(f"⊘ Skipped: {results['skipped']}")
        
        if results["failed"] > 0:
            print("\nFailed steps:")
            for detail in results["details"]:
                if detail["status"] == "failed":
                    print(f"  - Step {detail['step']}: {detail['description']}")
        
        print("="*80 + "\n")
        
        logger.info(f"Execution complete. Success: {results['success']}, Failed: {results['failed']}, Skipped: {results['skipped']}")
