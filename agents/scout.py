#!/usr/bin/env python3
"""
Scout Agent — scrape Google Maps businesses via Apify.

Connects to Apify (via apify-mcp-server or Apify REST API using APIFY_TOKEN
in .env) to scrape Google Maps businesses across all categories in a target
area (default: "Kandivali West, Mumbai" and "Borivali West, Mumbai").

Filters strictly for businesses with NO website (or only an Instagram/
Facebook link), rating >= 3.8, and a valid phone number or email.

Never processes or pitches the same place_id twice (see leads_db.py).
"""

import json
import os
import re
import urllib.request
import urllib.parse
import sys

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, PROJECT_DIR)
from agents.leads_db import upsert

DEFAULT_AREAS = ["Kandivali West, Mumbai", "Borivali West, Mumbai"]

GOOGLE_MAPS_ACTOR_ID = "compass~crawler-google-places"


def _api_request(url: str, token: str, payload: dict = None) -> dict:
    """Make a signed Apify REST API request."""
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=body, method="POST" if body else "GET")
    req.add_header("Authorization", f"Bearer {token}")
    if body:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        print(f"  ✗ Apify request failed: {exc}")
        return {}


def scrape_area(area: str, token: str, dry_run: bool = False) -> list:
    """
    Scrape one area.

    In dry-run mode returns hand-written sample businesses so the full
    pipeline can be exercised without spending Apify credits.
    In live mode it calls the Apify REST API for epctex/google-places-scraper.
    """
    if dry_run:
        # Sample businesses mirroring realistic Apify payloads for dry-run only.
        samples = [
            {
                "placeId": "ChIJ5Tco8_2LkkgR3_2NQaMiP_a",
                "name": "Shubham Clinic",
                "category": "Healthcare",
                "city": area,
                "phone": "+91-98210-12345",
                "email": "contact@shubhamclinic.com",
                "website": None,
                "website_status": "no_website",
                "rating": 4.2,
            },
            {
                "placeId": "ChIJ7XVyQ2eLkkgR3_2NQaMiP_a",
                "name": "Sakshi Beauty Salon",
                "category": "Beauty & Personal Care",
                "city": area,
                "phone": "+91-98210-67890",
                "email": "",
                "website": "https://instagram.com/sakhisisalon",
                "website_status": "instagram",
                "rating": 4.5,
            },
            {
                "placeId": "ChIJd7R2v3XLkkgR3_2NQaMiP_a",
                "name": "Mumbai Street Food",
                "category": "Food & Drink",
                "city": area,
                "phone": "+91-98210-11111",
                "email": "",
                "website": "https://mumbaistreetfood.in",
                "website_status": "active",
                "rating": 4.0,
            },
            {
                "placeId": "ChIJM_3Byo2LkkgR3_2NQaMiP_a",
                "name": "Borivali Park Clinic",
                "category": "Healthcare",
                "city": area,
                "phone": "+91-98210-54321",
                "email": "info@borivaliclinic.com",
                "website": None,
                "website_status": "no_website",
                "rating": 3.9,
            },
        ]
        return samples

    # Build Apify actor input
    input_payload = {
        "searchStringsArray": [f"clinics {area}", f"salons {area}", f"coaching classes {area}"],
        "maxCrawledPlacesPerSearch": 5,
        "language": "en",
    }
    run_url = f"https://api.apify.com/v2/acts/{GOOGLE_MAPS_ACTOR_ID}/runs"
    resp = _api_request(run_url, token, input_payload)
    run_id = resp.get("data", {}).get("id") or resp.get("id")
    if not run_id:
        print(f"  ✗ Could not start Apify run for {area}: {resp}")
        return []

    # Poll for completion
    import time
    dataset_id = None
    for _ in range(20):
        time.sleep(5)
        status_url = f"https://api.apify.com/v2/actor-runs/{run_id}"
        status = _api_request(status_url, token)
        status_val = status.get("data", {}).get("status")
        if status_val == "SUCCEEDED":
            dataset_id = status.get("data", {}).get("defaultDatasetId")
            break
        if status_val in ("FAILED", "ABORTED", "TIMED_OUT"):
            print(f"  ✗ Apify run {run_id} ended: {status_val}")
            return []

    if not dataset_id:
        print(f"  ✗ Apify run did not produce a dataset for {area}")
        return []

    items_url = f"https://api.apify.com/v2/datasets/{dataset_id}/items"
    items = _api_request(items_url, token)
    return items if isinstance(items, list) else []


def filter_business(business: dict) -> bool:
    """
    Return True if the business should be processed:
    - rating >= 3.8
    - NO website OR only Instagram/Facebook link
    - valid phone number OR email
    """
    rating = business.get("rating", 0) or 0
    if rating < 3.8:
        return False

    website_status = business.get("website_status", "")
    if website_status not in ("no_website", "instagram", "facebook"):
        # If we only have website_status from sampling, also derive from raw website url
        website = business.get("website", "")
        if website:
            return False

    phone = business.get("phone", "")
    email = business.get("email", "")
    has_contact = bool(re.sub(r"\D", "", phone)) or bool(email)
    if not has_contact:
        return False

    return True


def _normalize(raw: dict) -> dict | None:
    """Normalize an Apify/other payload into our lead fields."""
    place_id = raw.get("placeId") or raw.get("place_id")
    if not place_id:
        return None

    website_status = raw.get("website_status") or "no_website"
    website = raw.get("website") or raw.get("websiteUrl")
    if website and not website_status:
        if "instagram.com" in website:
            website_status = "instagram"
        elif "facebook.com" in website:
            website_status = "facebook"
        else:
            website_status = "active"

    return {
        "place_id": place_id,
        "name": raw.get("name") or raw.get("title", ""),
        "category": raw.get("category") or raw.get("categoryName", ""),
        "city": raw.get("city", ""),
        "phone": raw.get("phone", "") or raw.get("phoneNumber", ""),
        "email": raw.get("email", ""),
        "website_status": website_status,
        "rating": raw.get("rating", 0),
    }


def run_scout(
    areas: list[str] | None = None,
    api_token: str | None = None,
    limit: int = 50,
    dry_run: bool = False,
) -> dict:
    """
    Run the scout agent across specified areas.

    Args:
        areas: Target areas (default: Kandivali West, Mumbai / Borivali West, Mumbai)
        api_token: Apify API token (falls back to env APIFY_TOKEN)
        limit: Maximum leads to scrape
        dry_run: Use sample businesses instead of calling Apify

    Returns:
        Updated leads database
    """
    if areas is None:
        areas = DEFAULT_AREAS

    if api_token is None:
        api_token = os.environ.get("APIFY_TOKEN", "")

    new_leads = []
    total_scraped = 0

    for area in areas:
        print(f"Scouting area: {area}")
        results = scrape_area(area, api_token, dry_run=dry_run)

        for raw in results:
            total_scraped += 1
            norm = _normalize(raw)
            if not norm:
                continue

            # Dedup at the database level (never process the same place_id twice)
            lead = upsert(norm)
            if lead is None:
                print(f"  ~ Duplicate skipped: {norm['name']} ({norm['place_id']})")
                continue

            if filter_business(norm):
                new_leads.append(norm)
                print(
                    f"  ✓ Added: {norm['name']} "
                    f"(rating {norm['rating']}, {norm['website_status']})"
                )
            else:
                print(f"  ✗ Filtered out: {norm['name']}")

            if len(new_leads) >= limit:
                break

        if len(new_leads) >= limit:
            break

    print(f"\nScout complete: {len(new_leads)} new qualified leads out of "
          f"{total_scraped} businesses checked.")

    db_path = os.path.join(PROJECT_DIR, "data", "leads.json")
    with open(db_path, "r", encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Scout Agent")
    parser.add_argument("--areas", nargs="+", default=DEFAULT_AREAS)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--token", default=os.environ.get("APIFY_TOKEN", ""))
    args = parser.parse_args()

    run_scout(areas=args.areas, api_token=args.token, limit=args.limit,
              dry_run=args.dry_run)
