from abc import ABC, abstractmethod
from typing import List
from playwright.async_api import Page, BrowserContext
from src.models import TrekData

class BaseScraper(ABC):
    def __init__(self, context: BrowserContext):
        self.context = context

    @abstractmethod
    async def search_trek(self, trek_name: str) -> List[TrekData]:
        """
        Search for a trek by name and return a list of matching TrekData objects.
        """
        pass

    async def _get_page(self) -> Page:
        return await self.context.new_page()
