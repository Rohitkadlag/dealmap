# DineDiscount — Dining Deals Comparison App

## Overview

DineDiscount is an MVP mobile app for comparing dine-in discounts across three major dining platforms in Bengaluru:

- **Swiggy Dineout** — table bookings with 15–25% off
- **Zomato Dining** — Gold/Pro member deals up to 30% off
- **EazyDiner** — pre-booking discounts plus complimentary items

The app uses your location to surface the best deals at nearby restaurants, shows side-by-side platform comparisons, and lets you sort/filter by discount value, cuisine, or area.

---

## Project Structure

```
deaall/
├── docker-compose.yml              # PostgreSQL (PostGIS) + FastAPI backend
├── README.md                       # This file
│
├── backend/                        # FastAPI + SQLAlchemy backend
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env.example
│   ├── seed_data.py                # Script to load seed JSON into DB
│   └── app/
│       ├── main.py                 # FastAPI app + router registration
│       ├── models.py               # SQLAlchemy ORM models
│       ├── schemas.py              # Pydantic request/response schemas
│       ├── database.py             # DB engine + session factory
│       ├── crud.py                 # DB query helpers
│       └── routers/
│           ├── restaurants.py      # /restaurants endpoints
│           ├── offers.py           # /offers endpoints
│           ├── filters.py          # /filters endpoints
│           └── admin.py            # /admin endpoints (seed, sync)
│
├── mobile/                         # React Native iOS app
│   ├── package.json
│   ├── index.js
│   ├── ios/
│   │   ├── DineDiscount.xcworkspace
│   │   ├── Podfile
│   │   └── DineDiscount/
│   │       └── Info.plist
│   └── src/
│       ├── screens/
│       │   ├── HomeScreen.js
│       │   ├── DetailScreen.js
│       │   └── SearchScreen.js
│       ├── components/
│       │   ├── RestaurantCard.js
│       │   ├── OfferBadge.js
│       │   └── PlatformCompare.js
│       ├── api/
│       │   └── client.js
│       └── hooks/
│           └── useLocation.js
│
└── scrapers/
    ├── seed/
    │   └── bengaluru_restaurants.json   # 20+ restaurants with mock offers
    └── apify/
        ├── schedule_instructions.md     # How to deploy + schedule scrapers
        ├── swiggy-dineout/
        │   ├── actor.json
        │   ├── Dockerfile
        │   ├── package.json
        │   └── src/main.js
        ├── zomato-dining/
        │   ├── actor.json
        │   ├── Dockerfile
        │   ├── package.json
        │   └── src/main.js
        └── eazydiner/
            ├── actor.json
            ├── Dockerfile
            ├── package.json
            └── src/main.js
```

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Node.js | 18+ | https://nodejs.org |
| Python | 3.11+ | https://python.org |
| Docker Desktop | Latest | https://docker.com/products/docker-desktop |
| Docker Compose | v2+ | Bundled with Docker Desktop |
| Xcode | 15+ | Mac App Store |
| Ruby | 3.0+ | Pre-installed on macOS |
| CocoaPods | Latest | `sudo gem install cocoapods` |
| React Native CLI | Latest | `npm install -g react-native-cli` |

---

## Quick Start

### 1. Clone and configure environment

```bash
git clone <your-repo-url> deaall
cd deaall
cp backend/.env.example backend/.env
# Edit backend/.env if you need custom settings (defaults work for local dev)
```

### 2. Start Backend + Database

```bash
docker-compose up -d
```

Wait for both containers to be healthy:

```bash
docker-compose ps
# Both "db" and "backend" should show "healthy" or "running"
```

Watch backend logs (optional):

```bash
docker-compose logs -f backend
```

The backend API is now available at http://127.0.0.1:8000

Interactive API docs: http://127.0.0.1:8000/docs

### 3. Seed Development Data

```bash
docker-compose exec backend python seed_data.py
```

This loads `scrapers/seed/bengaluru_restaurants.json` into the database. You should see output like:

```
Inserted 21 restaurants, 47 platform offers.
```

Alternatively, call the API endpoint:

```bash
curl -X POST http://127.0.0.1:8000/admin/seed
```

### 4. Verify the API

```bash
# Health check
curl http://127.0.0.1:8000/health

# List nearby restaurants (coordinates for Koramangala)
curl "http://127.0.0.1:8000/restaurants/nearby?lat=12.9352&lng=77.6245&radius_km=3"

# Search by name
curl "http://127.0.0.1:8000/restaurants/search?q=toit"
```

### 5. Run iOS App in Simulator

```bash
cd mobile
npm install

# Install iOS pods
cd ios && pod install && cd ..

# Launch in simulator (iPhone 15 Pro)
npx react-native run-ios --simulator="iPhone 15 Pro"
```

The app connects to the backend at `http://127.0.0.1:8000` by default. This works because the iOS Simulator shares the host machine's network stack.

---

## Detailed Setup

### Backend (FastAPI) — Manual Setup Without Docker

If you prefer not to use Docker for the backend (you still need Docker for PostGIS):

```bash
cd backend

# Create and activate Python virtual environment
python3 -m venv venv
source venv/bin/activate          # macOS/Linux
# venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Open .env and set DATABASE_URL, SECRET_KEY, etc.
nano .env

# Run database migrations (creates tables)
python -c "from app.database import engine; from app.models import Base; Base.metadata.create_all(bind=engine)"

# Start development server with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

### Database (PostgreSQL + PostGIS)

PostGIS is required for the `ST_DWithin` geospatial queries used in "nearby restaurants" search. Do not use plain PostgreSQL — it will fail on startup.

#### Via Docker (recommended)

```bash
docker run -d --name dinedb \
  -e POSTGRES_USER=dineapp \
  -e POSTGRES_PASSWORD=dineapp123 \
  -e POSTGRES_DB=dinedb \
  -p 5432:5432 \
  postgis/postgis:15-3.3
```

#### Via docker-compose (preferred — includes backend)

```bash
docker-compose up -d db
```

#### Manual PostgreSQL + PostGIS (advanced)

1. Install PostgreSQL 15 from https://postgresql.org/download/
2. Install PostGIS extension: `brew install postgis` (macOS)
3. Create database:
   ```sql
   CREATE USER dineapp WITH PASSWORD 'dineapp123';
   CREATE DATABASE dinedb OWNER dineapp;
   \c dinedb
   CREATE EXTENSION postgis;
   ```

---

### iOS App in Xcode Simulator — Step by Step

1. **Install JavaScript dependencies:**
   ```bash
   cd mobile
   npm install
   ```

2. **Install iOS pods:**
   ```bash
   cd ios
   pod install
   cd ..
   ```
   If `pod install` fails, try `pod repo update` first.

3. **Set location permissions in Info.plist:**

   Open `mobile/ios/DineDiscount/Info.plist` and ensure these keys are present:
   ```xml
   <key>NSLocationWhenInUseUsageDescription</key>
   <string>DineDiscount uses your location to find nearby dining deals.</string>
   <key>NSLocationAlwaysAndWhenInUseUsageDescription</key>
   <string>DineDiscount uses your location to find nearby dining deals.</string>
   ```

4. **Open in Xcode (optional but useful for debugging):**
   ```bash
   open ios/DineDiscount.xcworkspace
   ```
   - Select a simulator from the toolbar (iPhone 15 Pro recommended)
   - Press `Cmd+R` to build and run

5. **Run from command line:**
   ```bash
   # Default simulator
   npx react-native run-ios

   # Specific simulator
   npx react-native run-ios --simulator="iPhone 15 Pro"

   # List available simulators
   xcrun simctl list devices available
   ```

6. **Set simulator location** (so "nearby" search works):
   - In iOS Simulator menu: **Features → Location → Custom Location...**
   - Enter: Latitude `12.9716`, Longitude `77.5946` (Bengaluru city center)

7. **Backend URL for simulator:**
   The iOS Simulator can reach your Mac's localhost via `127.0.0.1`. The default `API_BASE_URL` in `mobile/src/api/client.js` is already set to `http://127.0.0.1:8000`.

   If testing on a physical device, replace with your Mac's LAN IP:
   ```bash
   # Find your IP
   ifconfig | grep "inet " | grep -v 127.0.0.1
   # Example output: inet 192.168.1.42 ...
   # Update API_BASE_URL in mobile/src/api/client.js to http://192.168.1.42:8000
   ```

---

### Apify Scrapers — Setup and Deployment

The scrapers are Apify Actors that run in the cloud on a weekly schedule. They scrape live data from Swiggy Dineout, Zomato Dining, and EazyDiner, then push results to Apify datasets. The backend syncs these datasets into PostgreSQL.

For full deployment instructions, see:
```
scrapers/apify/schedule_instructions.md
```

Quick summary:

```bash
# Install Apify CLI
npm install -g apify-cli

# Login
apify login

# Deploy each actor
cd scrapers/apify/swiggy-dineout && apify push
cd ../zomato-dining && apify push
cd ../eazydiner && apify push
```

Then set up weekly schedules in the Apify console (see `schedule_instructions.md`).

Set these environment variables (in `backend/.env` or docker-compose environment):
```
APIFY_API_TOKEN=your_apify_token
APIFY_ACTOR_ID=your_default_actor_id
```

---

## API Endpoints

All endpoints return JSON. Base URL: `http://127.0.0.1:8000`

### Health & Info

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check — returns `{"status": "ok"}` |
| `GET` | `/docs` | Interactive Swagger UI |
| `GET` | `/redoc` | ReDoc API documentation |

### Restaurants

| Method | Path | Query Params | Description |
|--------|------|-------------|-------------|
| `GET` | `/restaurants/nearby` | `lat`, `lng`, `radius_km` (default 5), `platform`, `min_discount`, `cuisine`, `limit` (default 20) | Find restaurants near coordinates with active offers |
| `GET` | `/restaurants/search` | `q`, `city`, `locality`, `platform`, `limit` | Full-text search by name or cuisine |
| `GET` | `/restaurants/{id}` | — | Restaurant detail with all platform offers |

### Filters & Metadata

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/filters/areas` | List of available localities/areas |
| `GET` | `/filters/cuisines` | List of available cuisine types |
| `GET` | `/offers/platforms` | List of supported platforms with slugs |

### Admin

| Method | Path | Body | Description |
|--------|------|------|-------------|
| `POST` | `/admin/seed` | — | Load `bengaluru_restaurants.json` into DB |
| `POST` | `/admin/scrape/sync-apify` | `{"apify_run_id": "...", "platform_slug": "swiggy"}` | Fetch Apify dataset and upsert into DB |
| `DELETE` | `/admin/data/reset` | — | **Danger:** Drop and re-seed all data |

### Example Requests

```bash
# Find restaurants within 2km of Indiranagar
curl "http://127.0.0.1:8000/restaurants/nearby?lat=12.9784&lng=77.6408&radius_km=2"

# Only Zomato offers with 25%+ discount
curl "http://127.0.0.1:8000/restaurants/nearby?lat=12.9716&lng=77.5946&radius_km=5&platform=zomato&min_discount=25"

# Search for biryani restaurants
curl "http://127.0.0.1:8000/restaurants/search?q=biryani&city=Bengaluru"

# Sync results from an Apify run
curl -X POST http://127.0.0.1:8000/admin/scrape/sync-apify \
  -H "Content-Type: application/json" \
  -d '{"apify_run_id": "abc123xyz", "platform_slug": "swiggy"}'
```

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Default | Required | Description |
|----------|---------|----------|-------------|
| `DATABASE_URL` | `postgresql://dineapp:dineapp123@db:5432/dinedb` | Yes | PostgreSQL connection string |
| `SECRET_KEY` | `dev-secret-key-change-in-prod` | Yes | JWT/session secret — change in production |
| `APIFY_API_TOKEN` | _(empty)_ | For live scraping | Your Apify API token from https://console.apify.com/account/integrations |
| `APIFY_ACTOR_ID` | _(empty)_ | For live scraping | Default Apify Actor ID for manual triggers |
| `CORS_ORIGINS` | `["http://localhost:3000","http://127.0.0.1:8000"]` | No | Comma-separated list of allowed CORS origins |
| `LOG_LEVEL` | `info` | No | Logging level: `debug`, `info`, `warning`, `error` |
| `SEED_DATA_PATH` | `../scrapers/seed/bengaluru_restaurants.json` | No | Path to seed data JSON file |

### Docker Compose additional vars

| Variable | Description |
|----------|-------------|
| `APIFY_API_TOKEN` | Passed from host env via `${APIFY_API_TOKEN:-}` |
| `APIFY_ACTOR_ID` | Passed from host env via `${APIFY_ACTOR_ID:-}` |

Set host-level env vars before running docker-compose:
```bash
export APIFY_API_TOKEN=your_token_here
export APIFY_ACTOR_ID=username/swiggy-dineout-scraper
docker-compose up -d
```

---

## Architecture

### Data Flow

```
Apify Cloud (weekly schedule)
        │
        │  Playwright scrapes Swiggy / Zomato / EazyDiner
        │  Falls back to mock data if blocked
        ▼
Apify Dataset (JSON results)
        │
        │  POST /admin/scrape/sync-apify  (webhook or manual)
        ▼
FastAPI Backend  ──────────────────────────────►  PostgreSQL + PostGIS
   (Python 3.11)                                    │
        │                                           │  restaurants table
        │  REST JSON API                            │  platforms table
        ▼                                           │  offers table
React Native App (iOS)
   • Reads user GPS location
   • Calls /restaurants/nearby
   • Renders restaurant cards
   • Shows platform comparison
```

### Matching Algorithm

When the backend receives scraped data from Apify, it uses a combination of strategies to avoid duplicate restaurant records:

1. **Exact name + locality match** — fastest path
2. **Fuzzy name match** (Levenshtein distance < 3) within same locality
3. **Coordinate proximity** (within 100 meters) if coordinates are available
4. **Create new record** if no match found

Offers are upserted per `(restaurant_id, platform_id, offer_title)` composite key.

### PostGIS Geospatial Query

The `/restaurants/nearby` endpoint uses:

```sql
SELECT r.*, ST_Distance(r.location, ST_SetSRID(ST_MakePoint($lng, $lat), 4326)) AS distance_m
FROM restaurants r
JOIN offers o ON o.restaurant_id = r.id
WHERE ST_DWithin(
    r.location,
    ST_SetSRID(ST_MakePoint($lng, $lat), 4326)::geography,
    $radius_km * 1000
)
ORDER BY distance_m ASC
LIMIT $limit;
```

This uses the PostGIS `geography` type for accurate spherical distance calculations.

---

## Development Tips

### Backend

- **Auto-reload:** When using `docker-compose up`, the `./backend:/app` volume mount means code changes are picked up immediately via uvicorn's `--reload` flag.
- **Database GUI:** Connect to the DB with any PostgreSQL client (TablePlus, pgAdmin, DBeaver):
  - Host: `localhost`, Port: `5432`, DB: `dinedb`, User: `dineapp`, Password: `dineapp123`
- **Reset data:** `curl -X DELETE http://127.0.0.1:8000/admin/data/reset` then re-seed.
- **View logs:** `docker-compose logs -f backend`

### iOS App

- **Metro bundler:** In a separate terminal, run `npx react-native start` for faster rebuilds.
- **Flipper debugging:** Open Flipper desktop app for network inspection and React DevTools.
- **Mock location:** Set in iOS Simulator via Features → Location → Custom Location (lat: 12.9716, lng: 77.5946).
- **Fast refresh:** Edit any `.js` file in `mobile/src/` and the simulator updates instantly without full rebuild.

### Scrapers

- **Test with mock data** during development: set `use_mock: true` in actor input.
- **Local testing:** Run `npm start` inside a scraper directory with `apify_storage/key_value_stores/default/INPUT.json` present.
- **Skip live scraping** for CI: The actors gracefully fall back to mock data when blocked, so pipeline never fails.

---

## Extending the App

### Add a New City

1. Add restaurant entries to `scrapers/seed/bengaluru_restaurants.json` (or create a city-specific file).
2. Update the scraper actor input: `{ "city": "Mumbai" }`.
3. Call `/admin/seed` to reload or `/admin/scrape/sync-apify` after a new run.
4. Update the city dropdown in the mobile app's search screen.

### Add a New Platform

1. Insert a new `Platform` record into the database (slug, display_name, logo_url, color_hex).
2. Create a new Apify Actor at `scrapers/apify/<platform-name>/` following the same structure.
3. Add the platform's offer parsing to `backend/app/routers/admin.py`.
4. Add a platform badge component in `mobile/src/components/OfferBadge.js`.

### Add Android Support

The React Native codebase already uses cross-platform location APIs (`@react-native-community/geolocation`). To add Android:

1. In `mobile/android/app/src/main/AndroidManifest.xml`, add:
   ```xml
   <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
   ```
2. Run: `npx react-native run-android`
3. Update API URL if testing on a physical Android device (use your Mac's LAN IP).

### Add User Favorites

1. **Backend:** Add a `favorites` table with `(user_id, restaurant_id, created_at)` and a `POST /favorites` / `GET /favorites` endpoint.
2. **Mobile:** Persist favorites with `AsyncStorage` locally and sync to backend when authenticated.
3. **Auth:** Add JWT-based auth (`fastapi-users` library recommended) to the backend.

### Add Push Notifications for New Deals

1. Integrate Expo Notifications (or APNs directly) in the mobile app.
2. Add a `/notifications/subscribe` endpoint that stores device tokens.
3. After each Apify sync, the backend checks for new offers and pushes notifications to subscribers.

---

## Troubleshooting

### Docker

| Problem | Solution |
|---------|----------|
| `Error: PostGIS extension not found` | Make sure you're using `postgis/postgis:15-3.3` image, not `postgres:15` |
| `db` container exits immediately | Check port 5432 isn't already in use: `lsof -i :5432` |
| Backend can't reach DB | Wait for DB healthcheck: `docker-compose ps` should show "healthy" |
| Volume permission error | `docker-compose down -v` to reset volumes, then `up -d` |

### iOS / React Native

| Problem | Solution |
|---------|----------|
| `pod install` fails | Run `pod repo update` then retry |
| Build fails: "No simulator found" | Run `xcrun simctl list devices` to list available simulators |
| App can't connect to backend | Ensure docker-compose backend is running on port 8000; check simulator is using 127.0.0.1 not localhost |
| Location permission denied | In simulator: Settings → Privacy → Location Services → DineDiscount → Allow While Using |
| Metro bundler port conflict | Kill existing Metro: `kill $(lsof -t -i:8081)` then re-run |

### Scrapers

| Problem | Solution |
|---------|----------|
| All 0 results from live scrape | Sites blocked scraper; actor falls back to mock data automatically |
| `apify push` fails | Run `apify login` first; check you're in the actor directory |
| Apify webhook not firing | Check webhook URL is publicly accessible (use ngrok for local dev) |

---

## License

MIT — see `LICENSE` file.

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -m "Add my feature"`
4. Push to branch: `git push origin feature/my-feature`
5. Open a Pull Request

For major changes, please open an issue first to discuss the approach.
