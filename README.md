# Trek Scraper

A Python-based backend scraper to fetch and compare trek prices from popular Indian trekking websites.

## Supported Providers
- **Indiahikes**
- **Trek The Himalayas**

## Features
- **Unified Search**: Search for a trek (e.g., "Kedarkantha") across multiple providers.
- **Smart Filtering**: Automatically filters out blog posts and non-trek pages.
- **Robust Price Extraction**: Handles dynamic content and various DOM structures to find accurate trek fees.
- **JSON Output**: Returns structured data ready for frontend consumption.

## Setup

1.  **Clone the repository**
2.  **Create a virtual environment**:
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```
3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    playwright install
    ```

## Usage

Run the scraper using the command line interface:

```bash
python main.py "Trek Name"
```

**Example:**
```bash
python main.py "Kedarkantha"
```

**Output:**
```json
[
  {
    "provider": "Indiahikes",
    "trek_name": "Kedarkantha Trek 2026",
    "price": 11450.0,
    "currency": "INR",
    "duration": "6 days / 23 km",
    "url": "https://indiahikes.com/kedarkantha-trek"
  },
  {
    "provider": "Trek The Himalayas",
    "trek_name": "Kedarkantha Trek 2025...",
    "price": 10900.0,
    "currency": "INR",
    "duration": "6 Days |",
    "url": "https://trekthehimalayas.com/kedarkantha-trek"
  }
]
```

## Running Tests

To verify the scrapers are working correctly (connectivity and schema checks):

```bash
pytest
```
