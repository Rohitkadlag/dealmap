# Free Dining Scraper — Playwright + OpenAI

Replaces Apify. Uses headless Chromium to render Swiggy/Zomato dining pages,
then asks OpenAI (gpt-4o-mini) to extract structured restaurant + offer data.

## Setup

```bash
cd scrapers/free

# Install Python deps
pip install -r requirements.txt

# Install headless Chromium (one-time)
playwright install chromium

# Set your OpenAI key
export OPENAI_API_KEY=sk-...
```

## Usage

```bash
# Scrape both platforms, default Bengaluru localities
python scraper.py

# Single platform
python scraper.py --platform swiggy --city bangalore \
    --localities "koramangala,indiranagar,whitefield"

python scraper.py --platform zomato --city bangalore \
    --localities "koramangala,indiranagar,btm layout,hsr layout"

# Dry run — see extracted JSON without pushing to backend
python scraper.py --platform swiggy --dry-run

# Custom backend URL
python scraper.py --backend-url http://your-server:8000
```

## How it works

```
Playwright (headless Chrome)
  → navigate to dining listing page
  → scroll to load lazy content
  → extract visible page text (innerText)

OpenAI gpt-4o-mini
  → receives page text (~90k chars)
  → returns structured JSON: { restaurants: [...] }
  → each restaurant has name, address, locality, cuisine, rating, offers[]

Backend POST /admin/scrape/ingest
  → { platform_slug: "swiggy"|"zomato", items: [...] }
  → same upsert pipeline as Apify webhook
  → deduplicates restaurants using fuzzy matching
```

## Supported localities (pre-mapped URLs)

| Locality | Swiggy | Zomato |
|---|---|---|
| koramangala | ✅ | ✅ |
| indiranagar | ✅ | ✅ |
| whitefield | ✅ | ✅ |
| jp nagar | ✅ | ✅ |
| mg road | ✅ | ✅ |
| jayanagar | ✅ | ✅ |
| btm layout | ✅ | ✅ |
| hsr layout | ✅ | ✅ |
| marathahalli | ✅ | ✅ |
| electronic city | ✅ | ✅ |

Any other locality will auto-construct a URL from city + locality slug.

## Cost estimate (gpt-4o-mini)

~$0.001–0.003 per locality page (~90k chars ≈ ~22k tokens input).
10 localities × 2 platforms = ~20 API calls ≈ **$0.02–0.06 per full run**.
