/**
 * Swiggy Dineout Scraper — HTTP-only (no browser)
 *
 * Strategy: direct HTTP calls to Swiggy's mobile/internal REST APIs.
 * No Playwright — raw HTTP avoids headless-browser detection entirely.
 *
 * Input:  { city, localities, max_restaurants }
 * Output: Apify dataset items matching backend sync-apify schema.
 */

import { Actor, log } from 'apify';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const BASE_HEADERS = {
  'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
  'Accept': 'application/json, text/plain, */*',
  'Accept-Language': 'en-IN,en;q=0.9',
  'Referer': 'https://www.swiggy.com/',
  'Origin': 'https://www.swiggy.com',
  'Content-Type': 'application/json',
};

function parseOffer(text) {
  if (!text) return {};
  const t = text.trim();
  const pctRe = /(\d+(?:\.\d+)?)\s*%\s*off/i;
  const flatRe = /flat\s+(?:rs\.?|₹|inr)\s*(\d[\d,]*)\s*off/i;
  const uptoRe = /up\s*to\s+(?:rs\.?|₹|inr)\s*(\d[\d,]*)/i;
  const minRe  = /(?:on|above|over|min(?:imum)?\.?\s+order(?:\s+of)?)\s+(?:rs\.?|₹|inr)\s*(\d[\d,]*)/i;

  const pct  = pctRe.exec(t);
  const flat = flatRe.exec(t);
  const upto = uptoRe.exec(t);
  const min  = minRe.exec(t);

  return {
    discount_percentage: pct  ? parseFloat(pct[1])                       : null,
    discount_value:      flat ? parseFloat(flat[1].replace(/,/g, ''))    : null,
    max_discount:        upto ? parseFloat(upto[1].replace(/,/g, ''))    : null,
    min_order_value:     min  ? parseFloat(min[1].replace(/,/g, ''))     : null,
  };
}

function extractRestaurants(obj, depth = 0) {
  if (!obj || typeof obj !== 'object' || depth > 10) return [];
  const results = [];

  if (
    typeof obj.name === 'string' && obj.name.length > 1 &&
    (obj.latitude !== undefined || obj.lat !== undefined ||
     obj.offers !== undefined || obj.cuisines !== undefined ||
     obj.offerInfoV2 !== undefined || obj.dineOutOffer !== undefined)
  ) {
    results.push(obj);
  }

  for (const val of Object.values(obj)) {
    if (Array.isArray(val)) {
      for (const item of val) results.push(...extractRestaurants(item, depth + 1));
    } else if (val && typeof val === 'object') {
      results.push(...extractRestaurants(val, depth + 1));
    }
  }
  return results;
}

function normalizeRestaurant(raw, city, locality) {
  const offerList = raw.offerInfoV2?.offers || raw.offer_info?.offers
    || raw.dineOutOffer?.offers || raw.offers || [];
  const offers = offerList.map((o) => {
    const title = o.header || o.offerHeader || o.offer_string || o.title || o.text || '';
    const parsed = parseOffer(title);
    return {
      offer_title: title,
      discount_percentage: o.discount_percentage ?? parsed.discount_percentage ?? null,
      discount_value: o.discount_value ?? parsed.discount_value ?? null,
      max_discount: o.max_discount ?? o.maxDiscount ?? parsed.max_discount ?? null,
      min_order_value: o.min_order_value ?? o.minOrderValue ?? parsed.min_order_value ?? null,
      terms: o.tnc || o.terms || o.description || '',
      valid_days: o.valid_days || 'Mon-Sun',
      valid_times: o.valid_times || 'All day',
    };
  });
  const lat = raw.latitude ?? raw.location?.lat ?? raw.lat ?? null;
  const lng = raw.longitude ?? raw.location?.lng ?? raw.lng ?? null;
  const loc = raw.areaName || raw.locality || raw.area || raw.location?.area || locality || '';
  const rawCuisine = raw.cuisines || raw.cuisine || raw.cuisineString || '';
  const cuisine = Array.isArray(rawCuisine) ? rawCuisine.join(', ') : String(rawCuisine);
  const slug = raw.slugs?.restaurant;
  const sourceUrl = slug ? `https://www.swiggy.com/dineout/${slug}` : (raw.url || raw.deeplink || '');
  return {
    source: 'swiggy_dineout',
    name: raw.name || raw.restaurant_name || '',
    address: raw.address || raw.completeAddress || '',
    locality: loc,
    city,
    latitude: lat ? parseFloat(lat) : null,
    longitude: lng ? parseFloat(lng) : null,
    cuisine,
    rating: raw.avgRating ?? raw.avg_rating ?? raw.rating ?? raw.ratingNew ?? null,
    source_url: sourceUrl,
    scraped_at: new Date().toISOString(),
    offers,
  };
}

async function fetchWithHeaders(url, extraHeaders = {}) {
  const res = await fetch(url, {
    headers: { ...BASE_HEADERS, ...extraHeaders },
    redirect: 'follow',
  });
  if (!res.ok) return null;
  return res.json();
}

async function scrapeLocality({ lat, lng, city, locality, maxResults }) {
  const collected = new Map();

  // Endpoint 1: Swiggy Dineout restaurant list API
  const endpoints = [
    `https://api.swiggy.com/mapi/v1/dineout/restaurant/list?lat=${lat}&lng=${lng}&offset=0&count=${Math.min(maxResults, 50)}&sortKey=relevance`,
    `https://api.swiggy.com/dapi/v1/restaurant/list/update?lat=${lat}&lng=${lng}&pageType=DINEOUT&offset=0`,
    `https://www.swiggy.com/api/v2/dineout/restaurant/list?lat=${lat}&lng=${lng}&count=50`,
  ];

  for (const url of endpoints) {
    try {
      log.info(`[Swiggy] Trying: ${url.split('?')[0]}`);
      const data = await fetchWithHeaders(url);
      if (!data) continue;
      const found = extractRestaurants(data);
      for (const r of found) {
        if (r.name && !collected.has(r.name)) collected.set(r.name, r);
      }
      if (collected.size > 0) {
        log.info(`[Swiggy] Got ${collected.size} restaurants from direct API`);
        break;
      }
    } catch (e) {
      log.warning(`[Swiggy] Endpoint failed: ${e.message}`);
    }
    await sleep(500);
  }

  // Endpoint 2: Try Swiggy's search/dineout-listing page JSON
  if (collected.size < 3) {
    try {
      const citySlug = city.toLowerCase().replace(/\s+/g, '-');
      const localSlug = locality ? `${citySlug}-${locality.toLowerCase()}` : citySlug;
      const pageUrl = `https://www.swiggy.com/dineout/${localSlug}-restaurants`;
      log.info(`[Swiggy] Fetching page: ${pageUrl}`);
      const res = await fetch(pageUrl, {
        headers: {
          ...BASE_HEADERS,
          'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        },
      });
      if (res.ok) {
        const html = await res.text();
        const match = html.match(/<script id="__NEXT_DATA__" type="application\/json">(.*?)<\/script>/s);
        if (match) {
          try {
            const nextData = JSON.parse(match[1]);
            const found = extractRestaurants(nextData);
            for (const r of found) {
              if (r.name && !collected.has(r.name)) collected.set(r.name, r);
            }
            log.info(`[Swiggy] __NEXT_DATA__ yielded ${collected.size} restaurants`);
          } catch (_) {}
        }
      }
    } catch (e) {
      log.warning(`[Swiggy] Page fetch failed: ${e.message}`);
    }
  }

  return [...collected.values()].slice(0, maxResults);
}

// ---------------------------------------------------------------------------
// Actor entry point
// ---------------------------------------------------------------------------
await Actor.init();

const LOCALITY_COORDS = {
  dadar:     { lat: 19.0178, lng: 72.8478 },
  sion:      { lat: 19.0421, lng: 72.8697 },
  ghatkopar: { lat: 19.0858, lng: 72.9081 },
  bandra:    { lat: 19.0544, lng: 72.8402 },
};

const input = await Actor.getInput() ?? {};
const city       = input.city        ?? 'Mumbai';
const localities = input.localities  ?? ['dadar', 'sion', 'ghatkopar', 'bandra'];
const maxResults = input.max_restaurants ?? input.max_results ?? 100;

log.info(`[Swiggy Dineout] city=${city} localities=${localities.join(',')} max=${maxResults}`);

const allNormalized = [];
for (const locality of localities) {
  const coords = LOCALITY_COORDS[locality.toLowerCase()] ?? { lat: 19.0760, lng: 72.8777 };
  log.info(`[Swiggy] Scraping locality=${locality}`);
  try {
    const results = await scrapeLocality({ ...coords, city, locality, maxResults });
    if (results.length > 0) {
      const norm = results.map((r) => normalizeRestaurant(r, city, locality));
      allNormalized.push(...norm);
      log.info(`[Swiggy] ${locality}: ${norm.length} restaurants`);
    } else {
      log.warning(`[Swiggy] ${locality}: no results`);
    }
  } catch (err) {
    log.error(`[Swiggy] ${locality} error: ${err.message}`);
  }
  await sleep(1000);
}

if (allNormalized.length === 0) {
  await Actor.fail('[Swiggy] No restaurants found. Swiggy API may have changed or is blocking requests.');
}

log.info(`[Swiggy] Pushing ${allNormalized.length} total restaurants`);
await Actor.pushData(allNormalized);

log.info('[Swiggy Dineout] Done.');
await Actor.exit();
