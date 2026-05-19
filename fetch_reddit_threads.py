"""Convenience wrapper — delegates to scrapers.reddit. Use scrapers/run.py as the main entry point."""

import sys
from scrapers.reddit import fetch_reddit

if __name__ == "__main__":
    fetch_reddit()
    sys.exit(0)
