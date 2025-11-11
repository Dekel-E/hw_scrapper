# Agoda Hotel Scraper

> **Course Project**: This project was created as homework for the course "Human Factors in Data Science" at the Technion - Israel Institute of Technology.

A fast and efficient web scraper for Agoda hotels using Playwright.

## Features

- Search hotels by city name
- Filter by price range (min/max)
- Limit number of hotels to scrape
- Runs in headless mode (no browser UI)
- Saves results to Excel file
- Human-like behavior to avoid bot detection

## Requirements

- Python 3.8+
- See `requirements.txt` for dependencies

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd hw_scrapper
```

2. Create a virtual environment:
```bash
python -m venv .venv
```

3. Activate the virtual environment:
   - On Windows: `.venv\Scripts\activate`
   - On macOS/Linux: `source .venv/bin/activate`

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Install Playwright browsers:
```bash
playwright install firefox
```

## Usage

### Basic Example

```python
from agoda_scrapper import agoda_list_scraping

hotels = agoda_list_scraping(
    city_name='Amsterdam',
    max_hotels=50,
    min_price=20,
    max_price=10000
)
```

### Parameters

- `city_name` (str): City to search for (required)
- `max_hotels` (int): Maximum number of hotels to scrape (optional)
- `min_price` (int): Minimum price filter (optional)
- `max_price` (int): Maximum price filter (optional)
- `output_folder` (str): Folder to save Excel file (default: `excel_output`)

### Output

The scraper saves results to an Excel file in the format: `{city_name}_hotels.xlsx`

Each hotel includes:
- Hotel name
- Price
- Rating (stars)
- Booking URL


## Notes

- The scraper runs in headless mode for better performance
- Images and CSS are disabled to speed up loading
- Delays are randomized to simulate human behavior
- If no results match the criteria, the Excel file won't be created

## Troubleshooting

**Issue**: "Firefox not found"
- Solution: Run `playwright install firefox`

**Issue**: No hotels found
- Solution: Check city name spelling and try adjusting price filters

**Issue**: Slow performance
- Solution: Reduce `max_hotels` or increase `max_price` range

## License

This project is for educational purposes only.
