/**
 * Zomato Dining Scraper — HTTP-only (no browser)
 *
 * Strategy: direct HTTP calls to Zomato's webroutes and search APIs.
 * No Playwright — raw HTTP avoids headless-browser detection entirely.
 *
 * Input:  { city, city_slug, localities, max_restaurants }
 * Output: Apify dataset items matching backend sync-apify schema.
 */

import { Actor, log } from 'apify';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const BASE_HEADERS = {
  'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
  'Accept': 'application/json, text/plain, */*',
  'Accept-Language': 'en-IN,en;q=0.9',
  'Referer': 'https://www.zomato.com/',
  'x-requested-with': 'XMLHttpRequest',
};

function parseOffer(text) {
  if (!text) return {};
  const t = text.trim();
  const pctRe  = /(\d+(?:\.\d+)?)\s*%\s*off/i;
  const flatRe = /flat\s+(?:rs\.?|₹|inr)\s*(\d[\d,]*)\s*off/i;
  const uptoRe = /up\s*to\s+(?:rs\.?|₹|inr)\s*(\d[\d,]*)/i;
  const minRe  = /(?:on|above|over|min(?:imum)?\.?\s+order(?:\s+of)?)\s+(?:rs\.?|₹|inr)\s*(\d[\d,]*)/i;
  return {
    discount_percentage: (pctRe.exec(t)  || [])[1] ? parseFloat((pctRe.exec(t))[1]) : null,
    discount_value:      (flatRe.exec(t) || [])[1] ? parseFloat((flatRe.exec(t))[1].replace(/,/g,'')) : null,
    max_discount:        (uptoRe.exec(t) || [])[1] ? parseFloat((uptoRe.exec(t))[1].replace(/,/g,'')) : null,
    min_order_value:     (minRe.exec(t)  || [])[1] ? parseFloat((minRe.exec(t))[1].replace(/,/g,''))  : null,
  };
}

function extractRestaurants(obj, depth = 0) {
  if (!obj || typeof obj !== 'object' || depth > 10) return [];
  const results = [];
  const hasRestaurantShape = (
    typeof obj.name === 'string' && obj.name.length > 1 &&
    (obj.id !== undefined || obj.res_id !== undefined || obj.restaurant_id !== undefined) &&
    (obj.location !== undefined || obj.cuisines !== undefined || obj.dining_offers !== undefined || obj.gold_offer !== undefined)
  );
  if (hasRestaurantShape) results.push(obj);
  for (const val of Object.values(obj)) {
    if (Array.isArray(val)) for (const item of val) results.push(...extractRestaurants(item, depth + 1));
    else if (val && typeof val === 'object') results.push(...extractRestaurants(val, depth + 1));
  }
  return results;
}

function normalizeRestaurant(raw, city, locality) {
  const offerList = raw.gold_offer?.offers || raw.pro_offer?.offers
    || raw.offer?.offers || raw.offers || raw.dining_offers || [];
  const offers = offerList.map((o) => {
    const title = o.offer_string || o.offerString || o.title || o.description || o.tagline || o.header || '';
    const parsed = parseOffer(title);
    return {
      offer_title: title,
      discount_percentage: o.discount_percentage ?? parsed.discount_percentage ?? null,
      discount_value:      o.discount_value      ?? parsed.discount_value      ?? null,
      max_discount:        o.max_discount         ?? parsed.max_discount        ?? null,
      min_order_value:     o.min_order_value      ?? parsed.min_order_value     ?? null,
      terms:       o.tnc || o.terms || '',
      valid_days:  o.valid_days  || 'Mon-Sun',
      valid_times: o.valid_times || 'All day',
    };
  });
  const rawCuisine = raw.cuisines || raw.cuisine || (raw.establishment && raw.establishment.join(', ')) || '';
  const cuisine = Array.isArray(rawCuisine) ? rawCuisine.join(', ') : String(rawCuisine);
  const lat = raw.latitude ?? raw.lat ?? raw.location?.latitude ?? null;
  const lng = raw.longitude ?? raw.lng ?? raw.location?.longitude ?? null;
  const loc = raw.location?.localityName || raw.locality || raw.area_name || raw.location?.city_name || locality || '';
  const rating = raw.user_rating?.aggregate_rating ?? raw.aggregate_rating ?? raw.rating ?? null;
  const slug = raw.url || raw.deeplink || '';
  const sourceUrl = slug.startsWith('http') ? slug : slug ? `https://www.zomato.com${slug}` : '';
  return {
    source: 'zomato_dining',
    name: raw.name || raw.restaurant_name || '',
    address: raw.location?.address || raw.address || '',
    locality: loc,
    city,
    latitude: lat ? parseFloat(lat) : null,
    longitude: lng ? parseFloat(lng) : null,
    cuisine,
    rating: rating ? parseFloat(rating) : null,
    source_url: sourceUrl,
    scraped_at: new Date().toISOString(),
    offers,
  };
}

async function fetchJSON(url, headers = {}) {
  const res = await fetch(url, { headers: { ...BASE_HEADERS, ...headers }, redirect: 'follow' });
  if (!res.ok) return null;
  return res.json().catch(() => null);
}

async function scrapeLocality({ citySlug, locality, lat, lng, maxResults }) {
  const collected = new Map();
  const localitySlug = locality.toLowerCase().replace(/\s+/g, '-');

  // Strategy 1: webroutes/getPage API (Zomato's internal page-data API)
  try {
    const url = `https://www.zomato.com/webroutes/getPage?page_url=/${citySlug}/${localitySlug}/dining&location=&isMobile=0`;
    log.info(`[Zomato] webroutes API: /${citySlug}/${localitySlug}/dining`);
    const data = await fetchJSON(url);
    if (data) {
      const found = extractRestaurants(data);
      for (const r of found) if (r.name && !collected.has(r.name)) collected.set(r.name, r);
      log.info(`[Zomato] webroutes yielded ${collected.size} items`);
    }
  } catch (e) { log.warning(`[Zomato] webroutes failed: ${e.message}`); }

  await sleep(500);

  // Strategy 2: Zomato search API with geo-coordinates
  if (collected.size < 3) {
    try {
      const url = `https://www.zomato.com/search?q=&city_id=3&lat=${lat}&lon=${lng}&radius=2500&dining_type=dining&count=50`;
      log.info(`[Zomato] Search API for ${locality}`);
      const data = await fetchJSON(url);
      if (data) {
        const found = extractRestaurants(data);
        for (const r of found) if (r.name && !collected.has(r.name)) collected.set(r.name, r);
        log.info(`[Zomato] search API yielded ${collected.size} total`);
      }
    } catch (e) { log.warning(`[Zomato] search API failed: ${e.message}`); }
    await sleep(500);
  }

  // Strategy 3: Fetch HTML page and parse __NEXT_DATA__
  if (collected.size < 3) {
    try {
      const pageUrl = `https://www.zomato.com/${citySlug}/${localitySlug}/dining`;
      log.info(`[Zomato] Fetching HTML page: ${pageUrl}`);
      const res = await fetch(pageUrl, {
        headers: {
          ...BASE_HEADERS,
          'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
          'x-requested-with': undefined,
        },
        redirect: 'follow',
      });
      if (res.ok) {
        const html = await res.text();
        const match = html.match(/<script id="__NEXT_DATA__" type="application\/json">([\s\S]*?)<\/script>/);
        if (match) {
          const nextData = JSON.parse(match[1]);
          const found = extractRestaurants(nextData);
          for (const r of found) if (r.name && !collected.has(r.name)) collected.set(r.name, r);
          log.info(`[Zomato] __NEXT_DATA__ yielded ${collected.size} total`);
        }
      }
    } catch (e) { log.warning(`[Zomato] page fetch failed: ${e.message}`); }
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
const citySlug   = input.city_slug   ?? 'mumbai';
const localities = input.localities  ?? ['dadar', 'sion', 'ghatkopar', 'bandra'];
const maxResults = input.max_restaurants ?? input.max_results ?? 100;

log.info(`[Zomato Dining] city=${city} slug=${citySlug} localities=${localities.join(',')} max=${maxResults}`);

const allNormalized = [];
for (const locality of localities) {
  const coords = LOCALITY_COORDS[locality.toLowerCase()] ?? { lat: 19.0760, lng: 72.8777 };
  log.info(`[Zomato] Scraping locality=${locality}`);
  try {
    const results = await scrapeLocality({ citySlug, locality, ...coords, maxResults });
    if (results.length > 0) {
      const norm = results.map((r) => normalizeRestaurant(r, city, locality));
      allNormalized.push(...norm);
      log.info(`[Zomato] ${locality}: ${norm.length} restaurants`);
    } else {
      log.warning(`[Zomato] ${locality}: no results`);
    }
  } catch (err) {
    log.error(`[Zomato] ${locality} error: ${err.message}`);
  }
  await sleep(1500);
}

if (allNormalized.length === 0) {
  await Actor.fail('[Zomato] No restaurants found. Zomato API may require auth or is blocking requests.');
}

log.info(`[Zomato] Pushing ${allNormalized.length} total restaurants`);
await Actor.pushData(allNormalized);

log.info('[Zomato Dining] Done.');
await Actor.exit();
