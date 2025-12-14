from dataclasses import dataclass
from typing import Optional

@dataclass
class TrekData:
    provider: str
    trek_name: str
    price: Optional[float]
    currency: str
    duration: Optional[str]
    url: str
