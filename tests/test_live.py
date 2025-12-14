import pytest
from src.scrapers.indiahikes import IndiahikesScraper
from src.scrapers.tth import TTHScraper
from src.manager import ScraperManager

@pytest.mark.asyncio
async def test_indiahikes_smoke():
    # Simple Manual Setup for Test
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        scraper = IndiahikesScraper(context)
        
        results = await scraper.search_trek("Kedarkantha")
        
        assert len(results) > 0, "Should return at least one result"
        first = results[0]
        assert first.provider == "Indiahikes"
        assert first.price > 0
        assert "kedarkantha" in first.trek_name.lower()
        assert first.url.startswith("https://")

@pytest.mark.asyncio
async def test_tth_smoke():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(ignore_https_errors=True)
        scraper = TTHScraper(context)
        
        results = await scraper.search_trek("Kedarkantha")
        
        assert len(results) > 0, "Should return at least one result"
        first = results[0]
        assert first.provider == "Trek The Himalayas"
        assert first.price > 0
        assert "kedarkantha" in first.trek_name.lower()
        assert first.url.startswith("https://")
