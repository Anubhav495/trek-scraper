import asyncio
from typing import List, Optional
from playwright.async_api import Page
from src.scrapers.base import BaseScraper
from src.models import TrekData

class TTHScraper(BaseScraper):
    BASE_URL = "https://www.trekthehimalayas.com"

    async def search_trek(self, trek_name: str) -> List[TrekData]:
        page = await self._get_page()
        results = []
        try:
            # TTH often has SSL issues, assuming context handles ignore_https_errors
            await page.goto(self.BASE_URL, timeout=60000)
            
            # Search logic
            try:
                # Confirmed selector from debug
                search_input = page.locator("input[name='search-box']").first
                await search_input.wait_for(state="visible", timeout=10000)
                await search_input.fill(trek_name)
                await search_input.press("Enter")
                
                # Wait for navigation or results
                # Next page url usually has ?search-box=...
                await page.wait_for_timeout(5000) 
            except Exception as e:
                print(f"Search failed on TTH: {e}")
                return []

            # Extract links from results
            # We look for links containing the trek name slug
            trek_slug = trek_name.lower().replace(" ", "-")
            links = await page.locator("a").all()
            
            # Simple deduplication
            visited_urls = set()

            for link in links:
                href = await link.get_attribute("href")
                if not href: continue
                
                # Heuristic: Filter for relevant trek pages
                # looking for /trek-name or typical patterns
                if trek_slug in href.lower() or trek_name.lower() in (await link.text_content() or "").lower():
                    full_url = f"https://trekthehimalayas.com{href}" if href.startswith("/") else href
                    
                    if full_url in visited_urls: continue
                    visited_urls.add(full_url)
                    
                    # Filter out search page itself
                    if "search-box" in full_url: continue

                    print(f"Checking TTH result: {full_url}")
                    data = await self._scrape_trek_page(full_url, page)
                    if data and data.price: # Only add if we found a price
                        results.append(data)
                        if len(results) >= 1: break # Just get top result for now
            
        except Exception as e:
            print(f"Error scraping TTH: {e}")
        finally:
            await page.close()
            
        return results

    async def _scrape_trek_page(self, url: str, page: Page) -> Optional[TrekData]:
        new_page = await self.context.new_page()
        data = None
        try:
            await new_page.goto(url, timeout=60000)
            
            # Check for Internal Server Error title
            if "Internal Server Error" in await new_page.title():
                print(f"Skipping {url} (Internal Server Error)")
                return None

            name = await new_page.title()
            
            # Price extraction
            price = None
            candidates = []
            
            # Strategy 1: Specific Price Class/ID (High Confidence)
            # TTH uses <h3 class="price"> or #inr-price-discounted
            try:
                price_els = await new_page.locator(".price, #inr-price-discounted").all()
                for el in price_els:
                    if await el.is_visible():
                        text = await el.inner_text()
                        import re
                        vals = re.findall(r"([\d,]{4,})", text)
                        for v in vals:
                            try:
                                val = float(v.replace(",", ""))
                                if val > 2000 and val < 1000000:
                                    candidates.append(val)
                            except: pass
            except Exception as e:
                print(f"Strategy 1 failed: {e}")

            # Strategy 2: 5% GST (Medium Confidence)
            if not candidates:
                try:
                    gst_els = await new_page.locator("text=5% GST").all()
                    for el in gst_els:
                        # Traverse up to find container with price
                        parent = el
                        for _ in range(3):
                            parent = parent.locator("xpath=..")
                            text = await parent.inner_text()
                            vals = re.findall(r"([\d,]{4,})", text)
                            for v in vals:
                                try:
                                    val = float(v.replace(",", ""))
                                    if val > 2000 and val < 1000000:
                                        candidates.append(val)
                                except: pass
                except: pass

            # Strategy 3: Rs./INR (Low Confidence - Fallback)
            if not candidates:
                price_indicators = ["Rs.", "INR"]
                for ind in price_indicators:
                    elements = await new_page.locator(f"text={ind}").all()
                    for el in elements:
                        text = await el.evaluate("el => el.parentElement ? el.parentElement.innerText : el.innerText")
                        if text:
                            text = text.replace("\n", " ").strip()
                            import re
                            matches = re.findall(r"([\d,]{4,})", text)
                            for m in matches:
                                try:
                                    val = float(m.replace(",", ""))
                                    if val > 2000 and val < 1000000:
                                         # Filter out likely years (2024-2030) if loose matching
                                        if 2024 <= val <= 2030: continue
                                        candidates.append(val)
                                except: pass
            
            if candidates:
                # If we have multiple, usually the smallest valid one is the base price (discounted)
                # or max if listing is base + fees?
                # For 10,900 vs 21,247 (noise). The noise was 21247.
                # If we use .price class, we shouldn't get noise.
                # 10,900 is likely the correct one.
                # If we have [10900], select it.
                price = candidates[0] # Default to first found found by highest priority strategy
                
                # If we fell back to generic strategies and have multiple, be careful.
                # But .price should catch it.
                if len(candidates) > 1:
                     # Heuristic: Prefer values occurring most often? Or just max?
                     # Let's trust the first strategy if it yielded results
                     pass

            # Duration
            duration = None
            try:
                # Heuristic for duration
                duration_el = new_page.locator("text=Days").first
                if await duration_el.count() > 0:
                     duration = await duration_el.text_content()
                     duration = duration.strip()
            except: pass

            data = TrekData(
                provider="Trek The Himalayas",
                trek_name=name.split("|")[0].strip(),
                price=price,
                currency="INR",
                duration=duration,
                url=url
            )
        except Exception as e:
            print(f"Error parsing TTH page {url}: {e}")
        finally:
            await new_page.close()
            
        return data
