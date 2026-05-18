# Apify Scraper Deployment & Schedule Guide

## How it works (end-to-end)

```
Apify scheduler (weekly)
    │
    ▼
Actor runs (Swiggy / Zomato / EazyDiner)
    │  network-interception + residential proxy
    ▼
Apify Dataset  ──────────────────────────────────────────────────────────┐
                                                                          │
Apify Webhook (POST /admin/scrape/webhook on run SUCCEEDED)              │
    │                                                                     │
    ▼                                                                     ▼
Backend auto-syncs dataset → PostgreSQL/PostGIS           Manual: POST /admin/scrape/sync-apify
    │
    ▼
Mobile app reads real scraped data
```

---

## Step 1 — Create an Apify account and get your API token

1. Sign up at https://apify.com (free tier is sufficient for weekly runs)
2. Go to **Settings → Integrations → API Token**
3. Copy the token and set it in your backend `.env`:
   ```
   APIFY_API_TOKEN=apify_api_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

---

## Step 2 — Deploy the Actors

Install the Apify CLI:
```bash
npm install -g apify-cli
apify login    # paste your API token when prompted
```

### Deploy Swiggy Dineout Actor
```bash
cd scrapers/apify/swiggy-dineout
apify push
# Note the Actor ID printed at the end, e.g. "username/swiggy-dineout-scraper"
```

### Deploy Zomato Dining Actor
```bash
cd scrapers/apify/zomato-dining
apify push
```

### Deploy EazyDiner Actor
```bash
cd scrapers/apify/eazydiner
apify push
```

After each push, open the Apify Console → Actors to see your actor and note its **Actor ID** (looks like `abc123xyz`).

---

## Step 3 — Configure APIFY_ACTOR_ID in backend

Update `.env` with all three actor IDs (needed for webhook auto-routing):
```
APIFY_ACTOR_ID=swiggy:abc123xyz,zomato:def456uvw,eazydiner:ghi789rst
```

---

## Step 4 — Set up Apify Webhooks (auto-sync on run completion)

This is the key integration. When an Actor run succeeds, Apify POSTs to your backend and data is synced automatically — no manual step needed.

### Via Apify Console (recommended)
For **each** Actor:
1. Open the Actor in Apify Console
2. Go to **Settings → Webhooks → New Webhook**
3. Fill in:
   - **Events**: `RUN SUCCEEDED`
   - **URL**: `https://your-backend-domain/admin/scrape/webhook`
   - **Method**: `POST`
4. Save

> **Local development**: Use [ngrok](https://ngrok.com) to expose localhost:
> ```bash
> ngrok http 8000
> # Use the https://xxxx.ngrok-free.app URL as the webhook URL
> ```

### Via Apify API
```bash
APIFY_TOKEN="your_token_here"
ACTOR_ID="your_actor_id"
WEBHOOK_URL="https://your-backend-domain/admin/scrape/webhook"

curl -s -X POST "https://api.apify.com/v2/webhooks" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"isEnabled\": true,
    \"condition\": { \"actorRunStatus\": \"SUCCEEDED\" },
    \"requestUrl\": \"$WEBHOOK_URL\",
    \"eventTypes\": [\"ACTOR.RUN.SUCCEEDED\"],
    \"actorId\": \"$ACTOR_ID\"
  }"
```

---

## Step 5 — Schedule weekly runs

### Via Apify Console
For **each** Actor:
1. Open Actor → **Schedules** tab → **Create Schedule**
2. Set:
   - **Cron expression**: `0 20 * * 0` (Sunday 8:30 PM UTC = Monday 2:00 AM IST)
   - **Input**:
     - Swiggy:  `{ "lat": 12.9716, "lng": 77.5946, "city": "Bengaluru", "max_results": 100 }`
     - Zomato:  `{ "city_slug": "bangalore", "city": "Bengaluru", "lat": 12.9716, "lng": 77.5946, "max_results": 100 }`
     - EazyDiner: `{ "city": "bengaluru", "lat": 12.9716, "lng": 77.5946, "max_results": 100 }`

### IST-friendly schedule options

| IST time      | UTC cron         | Description             |
|---------------|------------------|-------------------------|
| Mon 2:00 AM   | `0 20 * * 0`     | Weekly, low traffic     |
| Sun 11:30 PM  | `30 18 * * 0`    | Sunday night            |
| Sat 2:00 AM   | `0 20 * * 5`     | Saturday morning IST    |

### Via Apify API
```bash
APIFY_TOKEN="your_token_here"
ACTOR_ID="your_swiggy_actor_id"

curl -s -X POST "https://api.apify.com/v2/schedules" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "weekly-swiggy-dineout",
    "cronExpression": "0 20 * * 0",
    "isEnabled": true,
    "timezone": "UTC",
    "actions": [{
      "type": "RUN_ACTOR",
      "actorId": "'"$ACTOR_ID"'",
      "runInput": {
        "contentType": "application/json; charset=utf-8",
        "body": "{\"lat\":12.9716,\"lng\":77.5946,\"city\":\"Bengaluru\",\"max_results\":100}"
      }
    }]
  }'
```

---

## Step 6 — Test the full pipeline (first run)

### Trigger a manual test run
```bash
# Run Swiggy actor immediately
curl -s -X POST "https://api.apify.com/v2/acts/YOUR_SWIGGY_ACTOR_ID/runs" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"lat":12.9716,"lng":77.5946,"city":"Bengaluru","max_results":20}'
```

### Watch the run
Open https://console.apify.com/actors/YOUR_ACTOR_ID#/runs and watch the logs.

### Manual sync (if webhook isn't set up yet)
When the run finishes, copy the **Run ID** or **Dataset ID** from the Console, then:
```bash
curl -s -X POST "http://localhost:8000/admin/scrape/sync-apify" \
  -H "Content-Type: application/json" \
  -d '{"apify_run_id": "DATASET_ID_HERE", "platform_slug": "swiggy"}'
```

### Verify data in DB
```bash
curl "http://localhost:8000/restaurants/nearby?lat=12.9716&lng=77.5946&radius_km=15"
```

---

## Proxy Configuration (critical for reliability)

Residential proxies dramatically reduce blocking. In Apify Console:

1. Go to **Settings → Proxy** on your account
2. Enable **Residential proxies**
3. The actors already call `Actor.createProxyConfiguration({ groups: ['RESIDENTIAL'], countryCode: 'IN' })`

Without residential proxies, Swiggy and Zomato may block the scraper. EazyDiner is more lenient.

**Cost estimate**: Each actor run uses ~5–10 residential proxy requests.  
At $8/GB (Apify standard rate), a typical Bengaluru restaurant scrape = < $0.05/run.  
Three actors weekly = **< $1/month** in proxy costs.

---

## Monitoring

Check scrape run history:
```bash
curl "http://localhost:8000/admin/scrape/runs"
```

Returns last 20 runs with status, records scraped, errors.

---

## Troubleshooting

| Problem | Cause | Fix |
|---------|-------|-----|
| Actor exits with "No restaurants found" | Site blocked request | Enable residential proxy; try different time |
| Webhook not triggering | URL unreachable | Use ngrok for local; check firewall for prod |
| `Platform not found` on sync | Platform not seeded | Restart backend (auto-seeds platforms on startup) |
| `APIFY_API_TOKEN not configured` | Missing env var | Set in `.env` and restart backend |
| Wrong platform auto-detected | `source` field missing | Set `APIFY_ACTOR_ID` mapping in `.env` |
