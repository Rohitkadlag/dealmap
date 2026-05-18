#!/usr/bin/env python3
"""
Free dining scraper — Playwright (headless Chromium) + OpenAI (gpt-4o-mini).

Flow per locality:
  1. Launch headless browser, navigate to Swiggy/Zomato dining listing page.
  2. Scroll to load lazy content.
  3. Extract visible page text (innerText, no HTML noise).
  4. Send text to OpenAI → get structured restaurant + offer JSON.
  5. POST to backend /admin/scrape/ingest.

Usage:
  python scraper.py --platform swiggy --city bangalore \\
      --localities "koramangala,indiranagar,whitefield"

  python scraper.py --platform zomato --city bangalore \\
      --localities "koramangala,indiranagar"

  python scraper.py --platform both --city bangalore \\
      --localities "koramangala,indiranagar,whitefield,jp nagar"

  # Dry run — print JSON, skip backend push
  python scraper.py --platform swiggy --dry-run

Environment variables:
  OPENAI_API_KEY   required
  BACKEND_URL      default http://127.0.0.1:8000
  OPENAI_MODEL     default gpt-4o-mini
"""

import argparse
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional

import httpx
from openai import OpenAI
from playwright.sync_api import Page, sync_playwright

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

BACKEND_URL   = os.getenv("BACKEND_URL",   "http://127.0.0.1:8000")
OPENAI_MODEL  = os.getenv("OPENAI_MODEL",  "gpt-4o-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

SCROLL_PAUSE_S = 1.5
MAX_SCROLLS    = 12
PAGE_TIMEOUT   = 35_000   # ms
MAX_TEXT_CHARS = 90_000   # chars sent to OpenAI per page (fits in 128k context)

# ---------------------------------------------------------------------------
# URL maps  (Bengaluru / Bangalore)
# ---------------------------------------------------------------------------

SWIGGY_URLS: Dict[str, str] = {
    "koramangala":  "https://www.swiggy.com/dineout/bangalore-koramangala-restaurants",
    "indiranagar":  "https://www.swiggy.com/dineout/bangalore-indiranagar-restaurants",
    "whitefield":   "https://www.swiggy.com/dineout/bangalore-whitefield-restaurants",
    "jp nagar":     "https://www.swiggy.com/dineout/bangalore-jp-nagar-restaurants",
    "mg road":      "https://www.swiggy.com/dineout/bangalore-mg-road-restaurants",
    "jayanagar":    "https://www.swiggy.com/dineout/bangalore-jayanagar-restaurants",
    "btm layout":   "https://www.swiggy.com/dineout/bangalore-btm-layout-restaurants",
    "hsr layout":   "https://www.swiggy.com/dineout/bangalore-hsr-layout-restaurants",
    "marathahalli": "https://www.swiggy.com/dineout/bangalore-marathahalli-restaurants",
    "electronic city": "https://www.swiggy.com/dineout/bangalore-electronic-city-restaurants",
}

ZOMATO_URLS: Dict[str, str] = {
    "koramangala":  "https://www.zomato.com/bangalore/koramangala-5th-block/dining",
    "indiranagar":  "https://www.zomato.com/bangalore/indiranagar/dining",
    "whitefield":   "https://www.zomato.com/bangalore/whitefield/dining",
    "jp nagar":     "https://www.zomato.com/bangalore/jp-nagar/dining",
    "mg road":      "https://www.zomato.com/bangalore/mg-road/dining",
    "jayanagar":    "https://www.zomato.com/bangalore/jayanagar/dining",
    "btm layout":   "https://www.zomato.com/bangalore/btm-layout/dining",
    "hsr layout":   "https://www.zomato.com/bangalore/hsr-layout/dining",
    "marathahalli": "https://www.zomato.com/bangalore/marathahalli/dining",
    "electronic city": "https://www.zomato.com/bangalore/electronic-city/dining",
}


def _build_url(platform: str, city: str, locality: str) -> str:
    key = locality.lower().strip()
    if platform == "swiggy":
        if key in SWIGGY_URLS:
            return SWIGGY_URLS[key]
        city_slug = city.lower().replace(" ", "-")
        loc_slug  = key.replace(" ", "-")
        return f"https://www.swiggy.com/dineout/{city_slug}-{loc_slug}-restaurants"
    else:
        if key in ZOMATO_URLS:
            return ZOMATO_URLS[key]
        city_slug = city.lower().replace(" ", "-")
        loc_slug  = key.replace(" ", "-")
        return f"https://www.zomato.com/{city_slug}/{loc_slug}/dining"


# ---------------------------------------------------------------------------
# Playwright helpers
# ---------------------------------------------------------------------------

_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


def _scroll_page(page: Page) -> None:
    for _ in range(MAX_SCROLLS):
        prev_h = page.evaluate("document.body.scrollHeight")
        page.evaluate("window.scrollBy(0, window.innerHeight * 3)")
        time.sleep(SCROLL_PAUSE_S)
        new_h = page.evaluate("document.body.scrollHeight")
        if new_h == prev_h:
            break


def fetch_page_text(pw, url: str) -> str:
    """Launch headless browser, render the page, scroll, return visible text."""
    browser = pw.chromium.launch(headless=True)
    context = browser.new_context(
        user_agent=_USER_AGENT,
        viewport={"width": 1440, "height": 900},
        locale="en-IN",
        timezone_id="Asia/Kolkata",
    )
    context.set_extra_http_headers({"Accept-Language": "en-IN,en;q=0.9"})
    page = context.new_page()
    text = ""
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=PAGE_TIMEOUT)
        # Wait a few seconds for JS to hydrate
        time.sleep(3)
        _scroll_page(page)
        text = page.inner_text("body", timeout=8000) or ""
    except Exception as exc:
        print(f"  [browser] {exc}", file=sys.stderr)
    finally:
        context.close()
        browser.close()
    return text


# ---------------------------------------------------------------------------
# OpenAI extraction
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = (
    "You are a precise JSON data extractor. "
    "Extract restaurant listing data from Indian food-delivery / dining web page text. "
    "Return only valid JSON, no markdown, no explanation."
)

_USER_PROMPT = """\
Platform : {platform}
City     : {city}
Locality : {locality}

Extract ALL restaurants from this dining listing page text.

Return a JSON object: {{ "restaurants": [ ... ] }}

Each restaurant object must have these fields:
  name              string   — restaurant name
  address           string   — street address (empty string if unknown)
  locality          string   — neighbourhood / area
  city              string
  cuisine           string   — comma-separated (e.g. "North Indian, Chinese")
  rating            float or null
  source_url        string   — link to restaurant page (empty string if unknown)
  offers            array    — list of offer objects (can be [])

Each offer object must have:
  offer_title          string   — full offer text as shown, e.g. "25% off up to ₹200"
  discount_percentage  int or null
  discount_value       float or null   — flat rupee amount off
  max_discount         float or null   — cap / upper limit on discount
  min_order_value      float or null
  terms                string or null
  valid_days           string          — default "Mon-Sun"
  valid_times          string          — default "All day"

Rules:
- Parse discount numbers from offer text when not explicit.
  e.g. "25% OFF" → discount_percentage=25
       "Flat ₹500 off" → discount_value=500
       "Up to ₹300" → max_discount=300
- Include restaurants even if they have no offers (empty offers array).
- Do NOT invent data. If a field is unknown, use null or empty string.

Page text (may be truncated):
---
{text}
---

Return ONLY: {{ "restaurants": [ ... ] }}
"""


def extract_restaurants_with_openai(
    client: OpenAI,
    platform: str,
    city: str,
    locality: str,
    page_text: str,
) -> List[Dict[str, Any]]:
    text_chunk = page_text[:MAX_TEXT_CHARS]
    prompt = _USER_PROMPT.format(
        platform=platform,
        city=city,
        locality=locality,
        text=text_chunk,
    )
    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user",   "content": prompt},
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )
        raw = response.choices[0].message.content or "{}"
        parsed = json.loads(raw)
        # Unwrap common wrapper keys
        for key in ("restaurants", "data", "items", "results"):
            if key in parsed and isinstance(parsed[key], list):
                return parsed[key]
        # If model returned a bare list (shouldn't with json_object mode)
        if isinstance(parsed, list):
            return parsed
        return []
    except json.JSONDecodeError as exc:
        print(f"  [openai] JSON parse error: {exc}", file=sys.stderr)
        return []
    except Exception as exc:
        print(f"  [openai] Error: {exc}", file=sys.stderr)
        return []


# ---------------------------------------------------------------------------
# Main scrape loop
# ---------------------------------------------------------------------------

def scrape_platform(
    pw,
    client: OpenAI,
    platform: str,
    city: str,
    localities: List[str],
) -> List[Dict[str, Any]]:
    source_tag = "swiggy_dineout" if platform == "swiggy" else "zomato_dining"
    all_items: List[Dict[str, Any]] = []

    for locality in localities:
        url = _build_url(platform, city, locality)
        print(f"\n[{platform.upper()}] {locality}")
        print(f"  URL : {url}")

        page_text = fetch_page_text(pw, url)
        if not page_text.strip():
            print("  [warn] Empty page — skipping", file=sys.stderr)
            continue

        char_count = len(page_text)
        print(f"  Page text : {char_count:,} chars → sending up to {MAX_TEXT_CHARS:,} to OpenAI")

        items = extract_restaurants_with_openai(client, platform, city, locality, page_text)

        # Tag each item
        for item in items:
            item.setdefault("source",   source_tag)
            item.setdefault("city",     city)
            item.setdefault("locality", locality)

        print(f"  Extracted : {len(items)} restaurants")
        all_items.extend(items)

        # Polite delay between localities
        time.sleep(2)

    return all_items


# ---------------------------------------------------------------------------
# Backend push
# ---------------------------------------------------------------------------

def push_to_backend(
    items: List[Dict[str, Any]],
    platform_slug: str,
    backend_url: str,
) -> None:
    url = f"{backend_url}/admin/scrape/ingest"
    payload = {"platform_slug": platform_slug, "items": items}
    try:
        resp = httpx.post(url, json=payload, timeout=120.0)
        resp.raise_for_status()
        data = resp.json()
        print(
            f"\n[backend] {platform_slug}: "
            f"scraped={data.get('records_scraped', 0)}  "
            f"created={data.get('records_created', 0)}  "
            f"updated={data.get('records_updated', 0)}"
        )
    except httpx.HTTPStatusError as exc:
        print(
            f"[backend error] {exc.response.status_code}: {exc.response.text}",
            file=sys.stderr,
        )
    except Exception as exc:
        print(f"[backend error] {exc}", file=sys.stderr)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

DEFAULT_LOCALITIES = "koramangala,indiranagar,whitefield,jp nagar,mg road"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Free dining scraper — Playwright + OpenAI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--platform",
        choices=["swiggy", "zomato", "both"],
        default="both",
        help="Which platform to scrape (default: both)",
    )
    parser.add_argument("--city",       default="bangalore", help="City name (default: bangalore)")
    parser.add_argument(
        "--localities",
        default=DEFAULT_LOCALITIES,
        help=f"Comma-separated localities (default: {DEFAULT_LOCALITIES})",
    )
    parser.add_argument(
        "--backend-url",
        default=BACKEND_URL,
        help=f"Backend base URL (default: {BACKEND_URL})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print extracted JSON to stdout; skip backend push",
    )
    parser.add_argument(
        "--model",
        default=OPENAI_MODEL,
        help=f"OpenAI model (default: {OPENAI_MODEL})",
    )
    args = parser.parse_args()

    api_key = OPENAI_API_KEY or os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        print("[error] OPENAI_API_KEY not set. Export it before running.", file=sys.stderr)
        sys.exit(1)

    localities = [loc.strip() for loc in args.localities.split(",") if loc.strip()]
    platforms  = ["swiggy", "zomato"] if args.platform == "both" else [args.platform]
    client     = OpenAI(api_key=api_key)

    print(f"Model      : {args.model}")
    print(f"City       : {args.city}")
    print(f"Localities : {localities}")
    print(f"Platforms  : {platforms}")
    print(f"Backend    : {args.backend_url}")
    print(f"Dry run    : {args.dry_run}")

    with sync_playwright() as pw:
        for platform in platforms:
            print(f"\n{'='*55}")
            print(f"  {platform.upper()} DINEOUT — {args.city.upper()}")
            print(f"{'='*55}")

            items = scrape_platform(pw, client, platform, args.city, localities)

            if not items:
                print(f"[warn] Nothing scraped for {platform}.")
                continue

            if args.dry_run:
                print(json.dumps(items, indent=2, ensure_ascii=False))
            else:
                slug = "swiggy" if platform == "swiggy" else "zomato"
                push_to_backend(items, slug, args.backend_url)

    print("\n[done]")


if __name__ == "__main__":
    main()
