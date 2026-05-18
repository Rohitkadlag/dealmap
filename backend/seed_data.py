"""
Seed script for the Deaall dining discount comparison app.

Contains comprehensive mock data for Bengaluru restaurants with realistic
platform listings and dining offers across Swiggy Dineout, Zomato Dining
and EazyDiner.

The `seed` function is idempotent — it checks for existing data before
inserting and returns the count of records created.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.restaurant import (
    DiningOffer,
    Platform,
    Restaurant,
    RestaurantPlatformListing,
)
from app.services.matching_service import normalize_name
from app.services.offer_service import mark_best_deals

# ---------------------------------------------------------------------------
# Data definitions
# ---------------------------------------------------------------------------

PLATFORMS = [
    {
        "name": "Swiggy Dineout",
        "slug": "swiggy",
        "base_url": "https://www.swiggy.com/dineout",
        "color": "#FF5722",
        "logo_url": None,
    },
    {
        "name": "Zomato Dining",
        "slug": "zomato",
        "base_url": "https://www.zomato.com",
        "color": "#E23744",
        "logo_url": None,
    },
    {
        "name": "EazyDiner",
        "slug": "eazydiner",
        "base_url": "https://www.eazydiner.com",
        "color": "#00897B",
        "logo_url": None,
    },
]

# fmt: off
RESTAURANTS_DATA: List[Dict[str, Any]] = [
    # --- Koramangala ---
    {
        "name": "Social",
        "locality": "Koramangala",
        "address": "118, Koramangala Industrial Layout, Koramangala, Bengaluru",
        "latitude": 12.9344,
        "longitude": 77.6261,
        "cuisine": "Continental, American, Finger Food",
        "avg_rating": 4.3,
        "primary_image_url": "https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.4, "review_count": 3200, "cuisine": "Continental, American",
                "source_url": "https://www.swiggy.com/dineout/koramangala/social",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 400.0, "valid_days": "Mon-Sun", "valid_times": "All day", "terms": "Valid on dine-in only. Min 2 pax."},
                    {"offer_title": "1+1 on selected beverages", "discount_percentage": None, "discount_value": None, "valid_days": "Mon-Thu", "valid_times": "12pm-6pm", "terms": "Valid on selected drinks."},
                ],
            },
            "zomato": {
                "rating": 4.3, "review_count": 5100, "cuisine": "Continental, American",
                "source_url": "https://www.zomato.com/bangalore/social-koramangala",
                "offers": [
                    {"offer_title": "25% off up to Rs 400", "discount_percentage": 25, "max_discount": 400.0, "min_order_value": 800.0, "valid_days": "Mon-Fri", "valid_times": "All day"},
                    {"offer_title": "Flat 30% off on food", "discount_percentage": 30, "max_discount": 600.0, "min_order_value": 1000.0, "valid_days": "Sat-Sun", "valid_times": "12pm-4pm"},
                ],
            },
            "eazydiner": {
                "rating": 4.2, "review_count": 1800, "cuisine": "Continental",
                "source_url": "https://www.eazydiner.com/bangalore/social-koramangala",
                "offers": [
                    {"offer_title": "Up to 25% off on food bill", "discount_percentage": 25, "max_discount": 500.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },
    {
        "name": "Truffles",
        "locality": "Koramangala",
        "address": "No 4, 2nd Cross Rd, Koramangala 5th Block, Bengaluru",
        "latitude": 12.9338,
        "longitude": 77.6243,
        "cuisine": "American, Burgers",
        "avg_rating": 4.4,
        "primary_image_url": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.5, "review_count": 4700, "cuisine": "American, Burgers",
                "source_url": "https://www.swiggy.com/dineout/koramangala/truffles",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 300.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.4, "review_count": 7200, "cuisine": "American, Burgers",
                "source_url": "https://www.zomato.com/bangalore/truffles-koramangala",
                "offers": [
                    {"offer_title": "Flat 20% off on food bill", "discount_percentage": 20, "max_discount": 400.0, "valid_days": "Mon-Sun", "valid_times": "12pm-7pm"},
                    {"offer_title": "25% off on weekday lunch", "discount_percentage": 25, "max_discount": 350.0, "valid_days": "Mon-Fri", "valid_times": "12pm-3pm"},
                ],
            },
        },
    },
    {
        "name": "The Fatty Bao",
        "locality": "Koramangala",
        "address": "2980, 12th Main, HAL 2nd Stage, Indiranagar, Bengaluru",
        "latitude": 12.9719,
        "longitude": 77.6412,
        "cuisine": "Asian, Pan Asian",
        "avg_rating": 4.2,
        "primary_image_url": "https://images.unsplash.com/photo-1563245372-f21724e3856d?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.2, "review_count": 2100, "cuisine": "Asian, Pan Asian",
                "source_url": "https://www.swiggy.com/dineout/indiranagar/the-fatty-bao",
                "offers": [
                    {"offer_title": "15% off on food bill", "discount_percentage": 15, "max_discount": 300.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.1, "review_count": 3800, "cuisine": "Pan Asian",
                "source_url": "https://www.zomato.com/bangalore/the-fatty-bao-indiranagar",
                "offers": [
                    {"offer_title": "20% off up to Rs 350", "discount_percentage": 20, "max_discount": 350.0, "min_order_value": 800.0, "valid_days": "Mon-Fri", "valid_times": "12pm-6pm"},
                ],
            },
            "eazydiner": {
                "rating": 4.0, "review_count": 980, "cuisine": "Pan Asian",
                "source_url": "https://www.eazydiner.com/bangalore/the-fatty-bao",
                "offers": [
                    {"offer_title": "Up to 20% off on food bill", "discount_percentage": 20, "max_discount": 400.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                    {"offer_title": "15% off on beverages", "discount_percentage": 15, "valid_days": "Mon-Sun", "valid_times": "5pm-11pm"},
                ],
            },
        },
    },

    # --- Indiranagar ---
    {
        "name": "Toit Brewpub",
        "locality": "Indiranagar",
        "address": "298, 100 Feet Rd, Indiranagar, Bengaluru",
        "latitude": 12.9784,
        "longitude": 77.6408,
        "cuisine": "Pub, Continental, North Indian",
        "avg_rating": 4.5,
        "primary_image_url": "https://images.unsplash.com/photo-1559526324-4b87b5e36e44?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.6, "review_count": 8900, "cuisine": "Continental, Pub",
                "source_url": "https://www.swiggy.com/dineout/indiranagar/toit-brewpub",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 500.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                    {"offer_title": "1+1 on craft beers", "discount_percentage": None, "discount_value": None, "valid_days": "Mon-Wed", "valid_times": "5pm-8pm", "terms": "Happy hours. Valid on selected drafts."},
                ],
            },
            "zomato": {
                "rating": 4.5, "review_count": 14200, "cuisine": "Continental, Pub Food",
                "source_url": "https://www.zomato.com/bangalore/toit-indiranagar",
                "offers": [
                    {"offer_title": "Flat 30% off on food", "discount_percentage": 30, "max_discount": 700.0, "min_order_value": 1200.0, "valid_days": "Mon-Fri", "valid_times": "12pm-4pm"},
                ],
            },
            "eazydiner": {
                "rating": 4.4, "review_count": 4200, "cuisine": "Pub, Continental",
                "source_url": "https://www.eazydiner.com/bangalore/toit-brewpub-indiranagar",
                "offers": [
                    {"offer_title": "Up to 25% off on food bill", "discount_percentage": 25, "max_discount": 600.0, "valid_days": "Mon-Sun", "valid_times": "12pm-7pm"},
                ],
            },
        },
    },
    {
        "name": "The Permit Room",
        "locality": "Indiranagar",
        "address": "Temple Trees, 12th Main Rd, Indiranagar, Bengaluru",
        "latitude": 12.9760,
        "longitude": 77.6393,
        "cuisine": "South Indian, Cocktail Bar",
        "avg_rating": 4.3,
        "primary_image_url": "https://images.unsplash.com/photo-1574936145840-28808d77a0b6?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.3, "review_count": 3400, "cuisine": "South Indian",
                "source_url": "https://www.swiggy.com/dineout/indiranagar/the-permit-room",
                "offers": [
                    {"offer_title": "20% off on food", "discount_percentage": 20, "max_discount": 400.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.4, "review_count": 6100, "cuisine": "South Indian",
                "source_url": "https://www.zomato.com/bangalore/the-permit-room-indiranagar",
                "offers": [
                    {"offer_title": "25% off up to Rs 500", "discount_percentage": 25, "max_discount": 500.0, "min_order_value": 900.0, "valid_days": "Mon-Fri", "valid_times": "All day"},
                    {"offer_title": "Flat 20% off on weekends", "discount_percentage": 20, "max_discount": 400.0, "valid_days": "Sat-Sun", "valid_times": "All day"},
                ],
            },
            "eazydiner": {
                "rating": 4.2, "review_count": 1500, "cuisine": "South Indian, Cocktail Bar",
                "source_url": "https://www.eazydiner.com/bangalore/the-permit-room",
                "offers": [
                    {"offer_title": "15% off on food bill", "discount_percentage": 15, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },
    {
        "name": "Hammered",
        "locality": "Indiranagar",
        "address": "100 Feet Rd, Indiranagar, Bengaluru",
        "latitude": 12.9771,
        "longitude": 77.6401,
        "cuisine": "American, Bar Food, Burgers",
        "avg_rating": 4.1,
        "primary_image_url": "https://images.unsplash.com/photo-1551782450-a2132b4ba21d?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.1, "review_count": 2200, "cuisine": "American, Bar Food",
                "source_url": "https://www.swiggy.com/dineout/indiranagar/hammered",
                "offers": [
                    {"offer_title": "20% off on food bill", "discount_percentage": 20, "max_discount": 350.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                    {"offer_title": "1+1 on beers", "discount_percentage": None, "valid_days": "Mon-Fri", "valid_times": "3pm-7pm"},
                ],
            },
            "zomato": {
                "rating": 4.0, "review_count": 3100, "cuisine": "American, Burgers",
                "source_url": "https://www.zomato.com/bangalore/hammered-indiranagar",
                "offers": [
                    {"offer_title": "Flat 25% off on total bill", "discount_percentage": 25, "max_discount": 500.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },

    # --- HSR Layout ---
    {
        "name": "Byg Brewski Brewing Company",
        "locality": "HSR Layout",
        "address": "Sarjapur Rd, HSR Layout, Bengaluru",
        "latitude": 12.9082,
        "longitude": 77.6476,
        "cuisine": "Continental, Pub, Brewery",
        "avg_rating": 4.4,
        "primary_image_url": "https://images.unsplash.com/photo-1514362453360-8f94243c9996?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.4, "review_count": 5600, "cuisine": "Continental, Brewery",
                "source_url": "https://www.swiggy.com/dineout/hsr/byg-brewski",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 500.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                    {"offer_title": "1+1 on craft beers", "valid_days": "Mon-Wed", "valid_times": "5pm-8pm"},
                ],
            },
            "zomato": {
                "rating": 4.3, "review_count": 9200, "cuisine": "Continental, Pub",
                "source_url": "https://www.zomato.com/bangalore/byg-brewski-hsr",
                "offers": [
                    {"offer_title": "Flat 30% off on food", "discount_percentage": 30, "max_discount": 800.0, "min_order_value": 1500.0, "valid_days": "Mon-Fri", "valid_times": "12pm-4pm"},
                    {"offer_title": "20% off on weekends", "discount_percentage": 20, "max_discount": 500.0, "valid_days": "Sat-Sun", "valid_times": "All day"},
                ],
            },
            "eazydiner": {
                "rating": 4.3, "review_count": 3100, "cuisine": "Continental, Brewery",
                "source_url": "https://www.eazydiner.com/bangalore/byg-brewski-hsr",
                "offers": [
                    {"offer_title": "Up to 25% off on food bill", "discount_percentage": 25, "max_discount": 600.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },
    {
        "name": "Fenny's Lounge & Kitchen",
        "locality": "HSR Layout",
        "address": "27th Main, HSR Layout Sector 2, Bengaluru",
        "latitude": 12.9118,
        "longitude": 77.6420,
        "cuisine": "Continental, Bar Food",
        "avg_rating": 4.0,
        "primary_image_url": "https://images.unsplash.com/photo-1600565193348-f74bd3c7ccdf?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.0, "review_count": 1700, "cuisine": "Continental, Bar Food",
                "source_url": "https://www.swiggy.com/dineout/hsr/fennys-lounge",
                "offers": [
                    {"offer_title": "20% off on food bill", "discount_percentage": 20, "max_discount": 300.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 3.9, "review_count": 2200, "cuisine": "Continental",
                "source_url": "https://www.zomato.com/bangalore/fennys-lounge-hsr",
                "offers": [
                    {"offer_title": "Flat 25% off on total bill", "discount_percentage": 25, "max_discount": 400.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                ],
            },
        },
    },
    {
        "name": "1Q1 - Crafted Food & Cocktails",
        "locality": "HSR Layout",
        "address": "BDA Complex, 27th Main Rd, HSR Layout, Bengaluru",
        "latitude": 12.9135,
        "longitude": 77.6434,
        "cuisine": "Cocktail Bar, Continental, American",
        "avg_rating": 4.2,
        "primary_image_url": "https://images.unsplash.com/photo-1470337458703-46ad1756a187?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.3, "review_count": 2900, "cuisine": "Continental, Cocktail Bar",
                "source_url": "https://www.swiggy.com/dineout/hsr/1q1-crafted",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 400.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                    {"offer_title": "Buy 1 Get 1 on cocktails", "valid_days": "Mon-Wed", "valid_times": "6pm-9pm"},
                ],
            },
            "eazydiner": {
                "rating": 4.1, "review_count": 1200, "cuisine": "American, Continental",
                "source_url": "https://www.eazydiner.com/bangalore/1q1-hsr",
                "offers": [
                    {"offer_title": "15% off on food bill", "discount_percentage": 15, "valid_days": "Mon-Sun", "valid_times": "All day"},
                    {"offer_title": "Up to 20% off including beverages", "discount_percentage": 20, "max_discount": 350.0, "valid_days": "Mon-Fri", "valid_times": "12pm-7pm"},
                ],
            },
        },
    },

    # --- MG Road / Central ---
    {
        "name": "Barbeque Nation",
        "locality": "MG Road",
        "address": "No 19, Rest House Rd, Off Brigade Rd, MG Road, Bengaluru",
        "latitude": 12.9759,
        "longitude": 77.6065,
        "cuisine": "BBQ, North Indian, Seafood",
        "avg_rating": 4.2,
        "primary_image_url": "https://images.unsplash.com/photo-1529543544282-ea669407fca3?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.2, "review_count": 6800, "cuisine": "BBQ, North Indian",
                "source_url": "https://www.swiggy.com/dineout/mg-road/barbeque-nation",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 600.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.1, "review_count": 11000, "cuisine": "BBQ, North Indian, Seafood",
                "source_url": "https://www.zomato.com/bangalore/barbeque-nation-mg-road",
                "offers": [
                    {"offer_title": "Flat 25% off on food", "discount_percentage": 25, "max_discount": 700.0, "min_order_value": 1200.0, "valid_days": "Mon-Fri", "valid_times": "All day"},
                    {"offer_title": "20% off on weekends", "discount_percentage": 20, "max_discount": 500.0, "valid_days": "Sat-Sun", "valid_times": "All day"},
                ],
            },
            "eazydiner": {
                "rating": 4.0, "review_count": 3200, "cuisine": "BBQ, North Indian",
                "source_url": "https://www.eazydiner.com/bangalore/barbeque-nation-mg-road",
                "offers": [
                    {"offer_title": "Up to 25% off on food bill", "discount_percentage": 25, "max_discount": 600.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },
    {
        "name": "Olive Beach",
        "locality": "MG Road",
        "address": "16, Wood St, Ashok Nagar, Bengaluru",
        "latitude": 12.9752,
        "longitude": 77.6038,
        "cuisine": "Mediterranean, Continental",
        "avg_rating": 4.3,
        "primary_image_url": "https://images.unsplash.com/photo-1466978913421-dad2ebd01d17?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.3, "review_count": 2800, "cuisine": "Mediterranean, Continental",
                "source_url": "https://www.swiggy.com/dineout/mg-road/olive-beach",
                "offers": [
                    {"offer_title": "20% off on food bill", "discount_percentage": 20, "max_discount": 600.0, "valid_days": "Mon-Fri", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.2, "review_count": 4500, "cuisine": "Mediterranean",
                "source_url": "https://www.zomato.com/bangalore/olive-beach",
                "offers": [
                    {"offer_title": "25% off up to Rs 600", "discount_percentage": 25, "max_discount": 600.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                ],
            },
            "eazydiner": {
                "rating": 4.3, "review_count": 1900, "cuisine": "Mediterranean, Continental",
                "source_url": "https://www.eazydiner.com/bangalore/olive-beach",
                "offers": [
                    {"offer_title": "Up to 30% off on food", "discount_percentage": 30, "max_discount": 800.0, "valid_days": "Mon-Fri", "valid_times": "12pm-7pm"},
                    {"offer_title": "15% off on food bill", "discount_percentage": 15, "valid_days": "Sat-Sun", "valid_times": "All day"},
                ],
            },
        },
    },

    # --- Whitefield ---
    {
        "name": "Farmlore",
        "locality": "Whitefield",
        "address": "Kadugodi Industrial Area, Whitefield, Bengaluru",
        "latitude": 12.9916,
        "longitude": 77.7476,
        "cuisine": "Farm-to-Table, Continental",
        "avg_rating": 4.6,
        "primary_image_url": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.6, "review_count": 1200, "cuisine": "Continental, Farm-to-Table",
                "source_url": "https://www.swiggy.com/dineout/whitefield/farmlore",
                "offers": [
                    {"offer_title": "15% off on total bill", "discount_percentage": 15, "max_discount": 500.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.7, "review_count": 2300, "cuisine": "Continental",
                "source_url": "https://www.zomato.com/bangalore/farmlore-whitefield",
                "offers": [
                    {"offer_title": "Flat 20% off on food", "discount_percentage": 20, "max_discount": 600.0, "min_order_value": 1500.0, "valid_days": "Mon-Fri", "valid_times": "12pm-6pm"},
                ],
            },
            "eazydiner": {
                "rating": 4.5, "review_count": 800, "cuisine": "Farm-to-Table, Continental",
                "source_url": "https://www.eazydiner.com/bangalore/farmlore",
                "offers": [
                    {"offer_title": "Up to 20% off on total bill", "discount_percentage": 20, "max_discount": 700.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },
    {
        "name": "Windmills Craftworks",
        "locality": "Whitefield",
        "address": "Opposite ITPL, Whitefield, Bengaluru",
        "latitude": 12.9910,
        "longitude": 77.7398,
        "cuisine": "Brewery, Continental, Pub",
        "avg_rating": 4.3,
        "primary_image_url": "https://images.unsplash.com/photo-1567529684892-09290a1b2d05?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.3, "review_count": 3800, "cuisine": "Continental, Brewery",
                "source_url": "https://www.swiggy.com/dineout/whitefield/windmills-craftworks",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 500.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                    {"offer_title": "1+1 on draught beers", "valid_days": "Mon-Wed", "valid_times": "5pm-8pm"},
                ],
            },
            "zomato": {
                "rating": 4.2, "review_count": 6100, "cuisine": "Continental, Pub",
                "source_url": "https://www.zomato.com/bangalore/windmills-craftworks",
                "offers": [
                    {"offer_title": "Flat 25% off on food", "discount_percentage": 25, "max_discount": 600.0, "valid_days": "Mon-Fri", "valid_times": "12pm-4pm"},
                ],
            },
        },
    },

    # --- Jayanagar ---
    {
        "name": "Nagarjuna Restaurant",
        "locality": "Jayanagar",
        "address": "44/1, Residency Rd, Jayanagar, Bengaluru",
        "latitude": 12.9311,
        "longitude": 77.5832,
        "cuisine": "Andhra, South Indian",
        "avg_rating": 4.1,
        "primary_image_url": "https://images.unsplash.com/photo-1567337710282-00832b415979?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.1, "review_count": 5200, "cuisine": "Andhra, South Indian",
                "source_url": "https://www.swiggy.com/dineout/jayanagar/nagarjuna",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 300.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.0, "review_count": 8700, "cuisine": "Andhra, South Indian",
                "source_url": "https://www.zomato.com/bangalore/nagarjuna-jayanagar",
                "offers": [
                    {"offer_title": "Flat 15% off on food", "discount_percentage": 15, "max_discount": 200.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },
    {
        "name": "Meghana Foods",
        "locality": "Jayanagar",
        "address": "1st Floor, 4th Block, Jayanagar, Bengaluru",
        "latitude": 12.9299,
        "longitude": 77.5820,
        "cuisine": "Biryani, Andhra, South Indian",
        "avg_rating": 4.4,
        "primary_image_url": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.5, "review_count": 9800, "cuisine": "Biryani, Andhra",
                "source_url": "https://www.swiggy.com/dineout/jayanagar/meghana-foods",
                "offers": [
                    {"offer_title": "20% off on food bill", "discount_percentage": 20, "max_discount": 350.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.4, "review_count": 15000, "cuisine": "Biryani, South Indian",
                "source_url": "https://www.zomato.com/bangalore/meghana-foods-jayanagar",
                "offers": [
                    {"offer_title": "Flat 20% off on biryani", "discount_percentage": 20, "max_discount": 300.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                    {"offer_title": "25% off on weekday lunch", "discount_percentage": 25, "max_discount": 400.0, "valid_days": "Mon-Fri", "valid_times": "12pm-3pm"},
                ],
            },
        },
    },

    # --- Sadashivanagar ---
    {
        "name": "The Black Rabbit",
        "locality": "Sadashivanagar",
        "address": "BDA Complex, Sadashivanagar, Bengaluru",
        "latitude": 13.0075,
        "longitude": 77.5794,
        "cuisine": "Continental, Bar Food",
        "avg_rating": 4.1,
        "primary_image_url": "https://images.unsplash.com/photo-1543007630-9710e4a00a20?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.1, "review_count": 1400, "cuisine": "Continental",
                "source_url": "https://www.swiggy.com/dineout/sadashivanagar/the-black-rabbit",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 350.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
            "eazydiner": {
                "rating": 4.0, "review_count": 700, "cuisine": "Continental, Bar Food",
                "source_url": "https://www.eazydiner.com/bangalore/the-black-rabbit",
                "offers": [
                    {"offer_title": "Up to 25% off on food bill", "discount_percentage": 25, "max_discount": 450.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },

    # --- Bannerghatta Road ---
    {
        "name": "Pecos",
        "locality": "Bannerghatta Road",
        "address": "13, Rest House Rd, Bannerghatta Rd, Bengaluru",
        "latitude": 12.8994,
        "longitude": 77.5989,
        "cuisine": "American, Continental, Pub",
        "avg_rating": 4.0,
        "primary_image_url": "https://images.unsplash.com/photo-1551024601-bec78aea704b?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.0, "review_count": 2100, "cuisine": "American, Continental",
                "source_url": "https://www.swiggy.com/dineout/bannerghatta/pecos",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 300.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 3.9, "review_count": 3600, "cuisine": "American, Pub",
                "source_url": "https://www.zomato.com/bangalore/pecos",
                "offers": [
                    {"offer_title": "Flat 20% off on food", "discount_percentage": 20, "max_discount": 350.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },

    # --- Lavelle Road ---
    {
        "name": "AB's - Absolute Barbecues",
        "locality": "Lavelle Road",
        "address": "52, Lavelle Rd, Bengaluru",
        "latitude": 12.9712,
        "longitude": 77.5965,
        "cuisine": "BBQ, North Indian, Continental",
        "avg_rating": 4.2,
        "primary_image_url": "https://images.unsplash.com/photo-1555939594-58d7cb561ad1?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.2, "review_count": 4400, "cuisine": "BBQ, Continental",
                "source_url": "https://www.swiggy.com/dineout/lavelle-road/abs-barbecues",
                "offers": [
                    {"offer_title": "20% off on total bill", "discount_percentage": 20, "max_discount": 500.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.1, "review_count": 7800, "cuisine": "BBQ, North Indian",
                "source_url": "https://www.zomato.com/bangalore/abs-absolute-barbecues-lavelle-road",
                "offers": [
                    {"offer_title": "Flat 25% off on food", "discount_percentage": 25, "max_discount": 600.0, "valid_days": "Mon-Fri", "valid_times": "12pm-4pm"},
                    {"offer_title": "20% off on weekends", "discount_percentage": 20, "max_discount": 400.0, "valid_days": "Sat-Sun", "valid_times": "All day"},
                ],
            },
            "eazydiner": {
                "rating": 4.1, "review_count": 2200, "cuisine": "BBQ, Continental",
                "source_url": "https://www.eazydiner.com/bangalore/abs-absolute-barbecues-lavelle-road",
                "offers": [
                    {"offer_title": "Up to 20% off on food bill", "discount_percentage": 20, "max_discount": 500.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },

    # --- Church Street ---
    {
        "name": "Hard Rock Cafe",
        "locality": "Church Street",
        "address": "Ground Floor, St. Patrick's Complex, Church St, Bengaluru",
        "latitude": 12.9745,
        "longitude": 77.6052,
        "cuisine": "American, Continental, Burger",
        "avg_rating": 4.0,
        "primary_image_url": "https://images.unsplash.com/photo-1585518419759-7fe2e0fbf8a6?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.0, "review_count": 3200, "cuisine": "American, Continental",
                "source_url": "https://www.swiggy.com/dineout/church-street/hard-rock-cafe",
                "offers": [
                    {"offer_title": "20% off on food bill", "discount_percentage": 20, "max_discount": 400.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.0, "review_count": 5600, "cuisine": "American",
                "source_url": "https://www.zomato.com/bangalore/hard-rock-cafe-church-street",
                "offers": [
                    {"offer_title": "Flat 25% off on food", "discount_percentage": 25, "max_discount": 500.0, "valid_days": "Mon-Fri", "valid_times": "All day"},
                ],
            },
            "eazydiner": {
                "rating": 3.9, "review_count": 1800, "cuisine": "American, Continental",
                "source_url": "https://www.eazydiner.com/bangalore/hard-rock-cafe",
                "offers": [
                    {"offer_title": "Up to 25% off on food bill", "discount_percentage": 25, "max_discount": 600.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },
    {
        "name": "The Humming Tree",
        "locality": "Indiranagar",
        "address": "12th Main Rd, Indiranagar, Bengaluru",
        "latitude": 12.9755,
        "longitude": 77.6380,
        "cuisine": "Live Music Venue, Bar Food",
        "avg_rating": 4.2,
        "primary_image_url": "https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.2, "review_count": 1600, "cuisine": "Bar Food, Continental",
                "source_url": "https://www.swiggy.com/dineout/indiranagar/the-humming-tree",
                "offers": [
                    {"offer_title": "20% off on food bill", "discount_percentage": 20, "max_discount": 300.0, "valid_days": "Mon-Thu", "valid_times": "All day"},
                ],
            },
            "zomato": {
                "rating": 4.3, "review_count": 2800, "cuisine": "Bar Food",
                "source_url": "https://www.zomato.com/bangalore/the-humming-tree",
                "offers": [
                    {"offer_title": "Flat 20% off on food", "discount_percentage": 20, "max_discount": 350.0, "valid_days": "Mon-Sun", "valid_times": "All day"},
                ],
            },
        },
    },
    {
        "name": "Shiro",
        "locality": "MG Road",
        "address": "UB City, Vittal Mallya Rd, Bengaluru",
        "latitude": 12.9726,
        "longitude": 77.5947,
        "cuisine": "Asian, Pan Asian, Sushi",
        "avg_rating": 4.3,
        "primary_image_url": "https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=800",
        "platforms": {
            "swiggy": {
                "rating": 4.3, "review_count": 2100, "cuisine": "Asian, Pan Asian",
                "source_url": "https://www.swiggy.com/dineout/mg-road/shiro",
                "offers": [
                    {"offer_title": "20% off on food bill", "discount_percentage": 20, "max_discount": 700.0, "valid_days": "Mon-Fri", "valid_times": "All day"},
                ],
            },
            "eazydiner": {
                "rating": 4.2, "review_count": 1400, "cuisine": "Pan Asian, Sushi",
                "source_url": "https://www.eazydiner.com/bangalore/shiro-ub-city",
                "offers": [
                    {"offer_title": "Up to 25% off on food bill", "discount_percentage": 25, "max_discount": 900.0, "valid_days": "Mon-Fri", "valid_times": "12pm-7pm"},
                    {"offer_title": "15% off on food bill", "discount_percentage": 15, "valid_days": "Sat-Sun", "valid_times": "All day"},
                ],
            },
        },
    },
]
# fmt: on


# ---------------------------------------------------------------------------
# Seed function
# ---------------------------------------------------------------------------


def seed(db: Session) -> int:
    """
    Idempotent seed function. Returns total count of restaurants created.
    """
    # Check if already seeded
    existing_count = db.execute(select(func.count(Restaurant.id))).scalar_one()
    if existing_count > 0:
        return 0

    # --- Ensure platforms exist ---
    platform_map: Dict[str, Platform] = {}
    for p_data in PLATFORMS:
        existing = db.execute(
            select(Platform).where(Platform.slug == p_data["slug"])
        ).scalars().first()
        if existing:
            platform_map[p_data["slug"]] = existing
        else:
            platform = Platform(
                name=p_data["name"],
                slug=p_data["slug"],
                base_url=p_data["base_url"],
                color=p_data["color"],
                logo_url=p_data.get("logo_url"),
            )
            db.add(platform)
            db.flush()
            platform_map[p_data["slug"]] = platform

    restaurants_created = 0

    for r_data in RESTAURANTS_DATA:
        lat = r_data["latitude"]
        lng = r_data["longitude"]

        location = func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326)

        restaurant = Restaurant(
            id=uuid.uuid4(),
            name=r_data["name"],
            normalized_name=normalize_name(r_data["name"]),
            locality=r_data["locality"],
            city="Bengaluru",
            address=r_data["address"],
            latitude=lat,
            longitude=lng,
            location=location,
            cuisine=r_data.get("cuisine"),
            avg_rating=r_data.get("avg_rating"),
            primary_image_url=r_data.get("primary_image_url"),
        )
        db.add(restaurant)
        db.flush()
        restaurants_created += 1

        for slug, pl_data in r_data.get("platforms", {}).items():
            platform = platform_map.get(slug)
            if not platform:
                continue

            listing = RestaurantPlatformListing(
                id=uuid.uuid4(),
                restaurant_id=restaurant.id,
                platform_id=platform.id,
                platform_name=r_data["name"],
                platform_address=r_data["address"],
                platform_locality=r_data["locality"],
                latitude=lat,
                longitude=lng,
                cuisine=pl_data.get("cuisine", r_data.get("cuisine")),
                rating=pl_data.get("rating"),
                review_count=pl_data.get("review_count"),
                source_url=pl_data.get("source_url"),
                last_scraped_at=datetime.now(timezone.utc),
                is_active=True,
            )
            db.add(listing)
            db.flush()

            for offer_data in pl_data.get("offers", []):
                offer = DiningOffer(
                    id=uuid.uuid4(),
                    listing_id=listing.id,
                    offer_title=offer_data["offer_title"],
                    discount_percentage=offer_data.get("discount_percentage"),
                    discount_value=offer_data.get("discount_value"),
                    max_discount=offer_data.get("max_discount"),
                    min_order_value=offer_data.get("min_order_value"),
                    terms=offer_data.get("terms"),
                    valid_days=offer_data.get("valid_days", "Mon-Sun"),
                    valid_times=offer_data.get("valid_times", "All day"),
                    is_active=True,
                )
                db.add(offer)

            db.flush()
            mark_best_deals(db, listing.id)

    db.commit()
    return restaurants_created


if __name__ == "__main__":
    import sys
    from app.database import SessionLocal, create_tables

    create_tables()
    db = SessionLocal()
    try:
        count = seed(db)
        print(f"Seeded {count} restaurants.")
    finally:
        db.close()
