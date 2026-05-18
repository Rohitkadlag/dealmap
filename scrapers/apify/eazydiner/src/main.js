/**
 * EazyDiner Scraper — HTTP-only (no browser)
 *
 * Strategy: direct HTTP calls to EazyDiner's REST API and website.
 * EazyDiner is generally more accessible than Swiggy/Zomato.
 *
 * Input:  { city, localities, max_restaurants }
 * Output: Apify dataset items matching backend sync-apify schema.
 */

import { Actor, log } from 'apify';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const BASE_HEADERS = {
  'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
  'Accept': 'application/json, text/plain, */*',
  'Accept-Language': 'en-IN,en;q=0.9',
  'Referer': 'https://www.eazydiner.com/',
};

function parseOffer(text) {
  if (!text) return {};
  const t = text.trim();
  const pctRe  = /(\d+(?:\.\d+)?)\s*%\s*off/i;
  const flatRe = /flat\s+(?:rs\.?|₹|inr)\s*(\d[\d,]*)\s*off/i;
  const uptoRe = /up\s*to\s+(?:rs\.?|₹|inr)\s*(\d[\d,]*)/i;
  const minRe  = /(?:on|above|over|min(?:imum)?\.?\s+order(?:\s+of)?)\s+(?:rs\.?|₹|inr)\s*(\d[\d,]*)/i;
  return {
    discount_percentage: (pctRe.exec(t)  || [])[1] ? parseFloat((pctRe.exec(t))[1])                     : null,
    discount_value:      (flatRe.exec(t) || [])[1] ? parseFloat((flatRe.exec(t))[1].replace(/,/g,''))   : null,
    max_discount:        (uptoRe.exec(t) || [])[1] ? parseFloat((uptoRe.exec(t))[1].replace(/,/g,''))   : null,
    min_order_value:     (minRe.exec(t)  || [])[1] ? parseFloat((minRe.exec(t))[1].replace(/,/g,''))    : null,
  };
}

function extractRestaurants(obj, depth = 0) {
  if (!obj || typeof obj !== 'object' || depth > 10) return [];
  const results = [];
  if (
    typeof obj.name === 'string' && obj.name.length > 1 &&
    (obj.id !== undefined || obj.restaurant_id !== undefined || obj.slug !== undefined) &&
    (obj.offers !== undefined || obj.deals !== undefined || obj.locality !== undefined ||
     obj.cuisine !== undefined || obj.cuisines !== undefined || obj.address !== undefined)
  ) results.push(obj);
  for (const val of Object.values(obj)) {
    if (Array.isArray(val)) for (const item of val) results.push(...extractRestaurants(item, depth + 1));
    else if (val && typeof val === 'object') results.push(...extractRestaurants(val, depth + 1));
  }
  return results;
}

function normalizeRestaurant(raw, city, locality) {
  const offerList = raw.offers || raw.deals || raw.deal || [];
  const offers = offerList.map((o) => {
    const title = o.title || o.offer_title || o.deal_title || o.heading || o.tag || o.text || '';
    const parsed = parseOffer(title);
    return {
      offer_title: title,
      discount_percentage: o.discount_percentage ?? parsed.discount_percentage ?? null,
      discount_value:      o.discount_value      ?? parsed.discount_value      ?? null,
      max_discount:        o.max_discount         ?? parsed.max_discount        ?? null,
      min_order_value:     o.min_order_value      ?? parsed.min_order_value     ?? null,
      terms:       o.tnc || o.terms || '',
      valid_days:  o.valid_days  || o.days   || 'Mon-Sun',
      valid_times: o.valid_times || o.timing || 'All day',
    };
  });
  if (offers.length === 0 && raw.offer) {
    const offerStr = typeof raw.offer === 'string' ? raw.offer : raw.offer.title || '';
    if (offerStr) {
      const parsed = parseOffer(offerStr);
      offers.push({ offer_title: offerStr, ...parsed, terms: '', valid_days: 'Mon-Sun', valid_times: 'All day' });
    }
  }
  const lat = raw.latitude ?? raw.lat ?? raw.geo?.lat ?? null;
  const lng = raw.longitude ?? raw.lng ?? raw.geo?.lng ?? null;
  const loc = raw.locality || raw.area || raw.neighbourhood || raw.location || locality || '';
  const rawCuisine = raw.cuisines || raw.cuisine || raw.cuisine_string || '';
  const cuisine = Array.isArray(rawCuisine) ? rawCuisine.join(', ') : String(rawCuisine);
  const slug = raw.url || raw.restaurant_url || raw.slug || '';
  const sourceUrl = slug.startsWith('http') ? slug : slug ? `https://www.eazydiner.com${slug}` : '';
  return {
    source: 'eazydiner',
    name: raw.name || raw.restaurant_name || raw.title || '',
    address: raw.address || raw.full_address || '',
    locality: loc,
    city,
    latitude: lat ? parseFloat(lat) : null,
    longitude: lng ? parseFloat(lng) : null,
    cuisine,
    rating: raw.rating ?? raw.avg_rating ?? raw.star_rating ?? null,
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

async function scrapeLocality({ city, locality, lat, lng, maxResults }) {
  const collected = new Map();
  const citySlug = `${city.toLowerCase()}-${locality.toLowerCase()}`;

  // Strategy 1: EazyDiner REST API
  const apiEndpoints = [
    `https://api.eazydiner.com/v3/restaurants?city=${citySlug}&lat=${lat}&lng=${lng}&limit=50&page=1`,
    `https://www.eazydiner.com/api/v2/restaurants?city=${citySlug}&limit=50`,
    `https://api.eazydiner.com/v2/restaurants?city=${city.toLowerCase()}&locality=${locality.toLowerCase()}&limit=50`,
  ];
  for (const url of apiEndpoints) {
    try {
      log.info(`[EazyDiner] API: ${url.split('?')[0]}`);
      const data = await fetchJSON(url);
      if (!data) continue;
      const found = extractRestaurants(data);
      for (const r of found) if (r.name && !collected.has(r.name)) collected.set(r.name, r);
      if (collected.size > 0) {
        log.info(`[EazyDiner] API yielded ${collected.size} items`);
        break;
      }
    } catch (e) { log.warning(`[EazyDiner] API failed: ${e.message}`); }
    await sleep(400);
  }

  // Strategy 2: Scrape HTML page for __NEXT_DATA__
  if (collected.size < 3) {
    try {
      const pageUrl = `https://www.eazydiner.com/${citySlug}/restaurants`;
      log.info(`[EazyDiner] HTML page: ${pageUrl}`);
      const res = await fetch(pageUrl, {
        headers: { ...BASE_HEADERS, 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' },
        redirect: 'follow',
      });
      if (res.ok) {
        const html = await res.text();
        // Try __NEXT_DATA__
        const nextMatch = html.match(/<script id="__NEXT_DATA__" type="application\/json">([\s\S]*?)<\/script>/);
        if (nextMatch) {
          try {
            const nextData = JSON.parse(nextMatch[1]);
            const found = extractRestaurants(nextData);
            for (const r of found) if (r.name && !collected.has(r.name)) collected.set(r.name, r);
            log.info(`[EazyDiner] __NEXT_DATA__ yielded ${collected.size} total`);
          } catch (_) {}
        }
        // Try data-* attributes with JSON-LD
        const ldMatches = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)];
        for (const m of ldMatches) {
          try {
            const d = JSON.parse(m[1]);
            const items = Array.isArray(d) ? d : [d];
            for (const item of items) {
              if (item['@type'] === 'Restaurant' && item.name && !collected.has(item.name)) {
                collected.set(item.name, {
                  name: item.name,
                  address: item.address?.streetAddress || item.address || '',
                  locality,
                  cuisine: item.servesCuisine || '',
                  rating: item.aggregateRating?.ratingValue ?? null,
                  url: item.url || '',
                  offers: [],
                });
              }
            }
          } catch (_) {}
        }
        log.info(`[EazyDiner] After HTML parse: ${collected.size} total`);
      }
    } catch (e) { log.warning(`[EazyDiner] page fetch failed: ${e.message}`); }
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
const city       = input.city        ?? 'mumbai';
const localities = input.localities  ?? ['dadar', 'sion', 'ghatkopar', 'bandra'];
const maxResults = input.max_restaurants ?? input.max_results ?? 100;

log.info(`[EazyDiner] city=${city} localities=${localities.join(',')} max=${maxResults}`);

const allNormalized = [];
for (const locality of localities) {
  const coords = LOCALITY_COORDS[locality.toLowerCase()] ?? { lat: 19.0760, lng: 72.8777 };
  log.info(`[EazyDiner] Scraping locality=${locality}`);
  try {
    const results = await scrapeLocality({ city, locality, ...coords, maxResults });
    if (results.length > 0) {
      const norm = results.map((r) => normalizeRestaurant(r, city, locality));
      allNormalized.push(...norm);
      log.info(`[EazyDiner] ${locality}: ${norm.length} restaurants`);
    } else {
      log.warning(`[EazyDiner] ${locality}: no results`);
    }
  } catch (err) {
    log.error(`[EazyDiner] ${locality} error: ${err.message}`);
  }
  await sleep(1000);
}

if (allNormalized.length === 0) {
  await Actor.fail('[EazyDiner] No restaurants found. API may have changed or is blocking requests.');
}

log.info(`[EazyDiner] Pushing ${allNormalized.length} total restaurants`);
await Actor.pushData(allNormalized);

log.info('[EazyDiner] Done.');
await Actor.exit();
