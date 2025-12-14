import asyncio
from typing import List
from playwright.async_api import async_playwright
from src.models import TrekData
from src.scrapers.indiahikes import IndiahikesScraper
from src.scrapers.tth import TTHScraper

class ScraperManager:
    def __init__(self):
        self.scrapers = []

    async def run_search(self, trek_name: str) -> List[TrekData]:
        all_results = []
        async with async_playwright() as p:
            # TTH has expired SSL, so we ignore https errors
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(ignore_https_errors=True)
            
            # Register scrapers
            self.scrapers = [
                IndiahikesScraper(context),
                TTHScraper(context)
            ]
            
            tasks = [scraper.search_trek(trek_name) for scraper in self.scrapers]
            results_list = await asyncio.gather(*tasks, return_exceptions=True)
            
            for res in results_list:
                if isinstance(res, list):
                    all_results.extend(res)
                else:
                    print(f"Scraper failed: {res}")
                    
            await browser.close()
            
        return all_results
