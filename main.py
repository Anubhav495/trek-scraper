import asyncio
import argparse
import json
from dataclasses import asdict
from src.manager import ScraperManager

async def main():
    parser = argparse.ArgumentParser(description="Trek Scraper CLI")
    parser.add_argument("trek_name", help="Name of the trek to search for")
    args = parser.parse_args()

    print(f"Searching for: {args.trek_name}...")
    manager = ScraperManager()
    results = await manager.run_search(args.trek_name)
    
    # Convert to JSON-friendly format
    json_output = json.dumps([asdict(r) for r in results], indent=2)
    print(json_output)

if __name__ == "__main__":
    asyncio.run(main())
