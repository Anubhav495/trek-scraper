import asyncio
from typing import List, Optional
from playwright.async_api import Page
from src.scrapers.base import BaseScraper
from src.models import TrekData

class IndiahikesScraper(BaseScraper):
    BASE_URL = "https://indiahikes.com"

    async def search_trek(self, trek_name: str) -> List[TrekData]:
        page = await self._get_page()
        results = []
        try:
            await page.goto(self.BASE_URL, timeout=60000)
            
            # Specific selector found by inspection
            search_input_selector = "input.website-search_searchInput__10_X6, input[placeholder*='Search']"
            search_input = page.locator(search_input_selector).first
            await search_input.wait_for(state="visible", timeout=10000)
            await search_input.fill(trek_name)
            
            # Wait for autocomplete results
            results_wrapper_selector = ".p-autocomplete-panel, .p-autocomplete-items-wrapper"
            try:
                await page.wait_for_selector(results_wrapper_selector, timeout=5000)
            except:
                print("Autocomplete dropdown did not appear, trying Enter key.")
                await search_input.press("Enter")
                # Fallback to waiting for a generic card if direct autocomplete fails
                await page.wait_for_timeout(3000)

            # Extract links from autocomplete or results page
            # Autocomplete items usually have a specific class
            autocomplete_items = await page.locator(".website-search_searchItem__Wj1lh").all()
            
            if autocomplete_items:
                print(f"Found {len(autocomplete_items)} autocomplete suggestions.")
                for item in autocomplete_items[:3]:
                    url = await item.get_attribute("href")
                    if url:
                         full_url = f"{self.BASE_URL}{url}" if not url.startswith("http") else url
                         
                         # Filter out obvious non-trek pages (articles, guides)
                         # Real trek pages usually look like /kedarkantha-trek (short-ish slug)
                         # Articles often have /information/ or very long questions
                         if "/information/" in full_url:
                             continue
                         
                         # Heuristic: Skip if URL slug has many dashes (likely an article title)
                         slug = full_url.split("/")[-1]
                         if slug.count("-") > 4: # e.g. "kedarkantha-trek" (1 dash) vs "which-route-is-best" (3 dashes)
                             # Loose heuristic, but useful for now
                             pass

                         trek_data = await self._scrape_trek_page(full_url, page)
                         if trek_data and trek_data.price: # Only return if we found a price (strong indicator it's a product)
                             results.append(trek_data)
            else:
                print("No autocomplete items found.")

        except Exception as e:
            print(f"Error scraping Indiahikes: {e}")
        finally:
            await page.close()
            
        return results

    async def _scrape_trek_page(self, url: str, page: Page) -> Optional[TrekData]:
        new_page = await self.context.new_page()
        data = None
        try:
            await new_page.goto(url, timeout=60000)
            
            # Verify it's a trek page by looking for "Trek Fee" or similar
            if await new_page.locator("text=Trek Fee").count() == 0:
                print(f"Skipping {url} - No 'Trek Fee' found (likely an article).")
                await new_page.close()
                return None

            name = await new_page.title()
            name = name.split("|")[0].strip()
            
            # Price extraction logic (heuristic)
            price = None
            candidates = []
            # Price extraction logic (heuristic)
            price = None
            candidates = []
            try:
                # Find all elements containing "₹"
                price_elements = await new_page.locator("text=₹").all()
                for element in price_elements:
                     # Go up up to 3 levels to find the container that includes the numeric price
                    text = await element.evaluate("""el => {
                        let p = el;
                        for(let i=0; i<3; i++) {
                            if (!p.parentElement) break;
                            p = p.parentElement;
                            if (p.innerText && /[0-9]{3,}/.test(p.innerText)) {
                                return p.innerText;
                            }
                        }
                        return el.innerText;
                    }""")
                    
                    if text:
                        text = text.replace("\n", " ").strip()
                        import re
                        matches = re.findall(r"₹\s*([\d,]+)|([\d,]+)", text) # Match "₹ 11450" OR just "11450" if in same block
                        # The regex needs to be careful not to pick up dates/alt text
                        # Since we pivoted on "₹", we can be a bit looser but safer to stick to strict patterns if possible.
                        # The text returned is likely "₹ 11,450" or "₹\n11,450".
                        
                        # Simplified regex to find any large number in this block since we are near a ₹
                        vals = re.findall(r"([\d,]{4,})", text) # Look for at least 4 digits (1,000+)
                        for v in vals:
                            try:
                                val = float(v.replace(",", ""))
                                if val > 2000 and val < 1000000: 
                                    candidates.append(val)
                            except: pass
                
                if candidates:
                    price = max(candidates)

            except Exception as e:
                print(f"Price extraction error: {e}")

            # Duration extraction logic
            duration = None
            try:
                duration_loc = new_page.locator("text=Days").first
                if await duration_loc.count() > 0:
                     duration = await duration_loc.text_content()
                     duration = duration.strip()
            except: pass

            data = TrekData(
                provider="Indiahikes",
                trek_name=name,
                price=price,
                currency="INR",
                duration=duration,
                url=url
            )
        except Exception as e:
            print(f"Error parsing page {url}: {e}")
        finally:
            await new_page.close()
        
        return data
