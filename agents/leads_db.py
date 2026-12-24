#!/usr/bin/env python3
"""
Lead database helpers.

Every scraped business is tracked by place_id in data/leads.json with:
place_id, name, category, city, phone, email, website_status, demo_url,
pass_count, reset_count, outreach_status.

The same place_id is never processed or pitched twice: scout() refuses to
insert a duplicate, and outreach() skips any lead whose outreach_status is
not "pending".
"""

import json
import os
import time

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEADS_DB_PATH = os.path.join(PROJECT_DIR, "data", "leads.json")

VALID_OUTREACH_STATUSES = ("pending", "emailed", "whatsapp_queued", "contacted")


def load() -> dict:
    """Load the leads database (creating it if missing)."""
    if not os.path.exists(LEADS_DB_PATH):
        save({"leads": [], "metadata": {"last_updated": "", "total_scraped": 0}})
    with open(LEADS_DB_PATH, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            # Corrupt file: never crash the pipeline over bookkeeping.
            return {"leads": [], "metadata": {"last_updated": "", "total_scraped": 0}}


def save(db: dict) -> None:
    db["metadata"]["last_updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tmp = LEADS_DB_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)
    os.replace(tmp, LEADS_DB_PATH)


def find(place_id: str) -> dict:
    """Return the lead with this place_id, or None."""
    for lead in load()["leads"]:
        if lead.get("place_id") == place_id:
            return lead
    return None


def exists(place_id: str) -> bool:
    return find(place_id) is not None


def new_lead(business: dict) -> dict:
    """Build a lead record with the standard fields and defaults."""
    return {
        "place_id": business["place_id"],
        "name": business.get("name", ""),
        "category": business.get("category", ""),
        "city": business.get("city", ""),
        "phone": business.get("phone", ""),
        "email": business.get("email", ""),
        "website_status": business.get("website_status", "no_website"),
        "demo_url": "",
        "pass_count": 0,
        "reset_count": 0,
        "outreach_status": "pending",
        "rating": business.get("rating", 0),
        "dry_run": bool(business.get("dry_run", False)),
        "first_seen": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


def upsert(business: dict) -> dict:
    """Insert a new lead. Returns None if the place_id already exists."""
    if exists(business["place_id"]):
        return None
    db = load()
    lead = new_lead(business)
    db["leads"].append(lead)
    save(db)
    return lead


def update(place_id: str, **fields) -> None:
    """Update fields on an existing lead."""
    db = load()
    for lead in db["leads"]:
        if lead.get("place_id") == place_id:
            for key, value in fields.items():
                lead[key] = value
            break
    save(db)


def pending() -> list:
    """All leads that still need a site built and outreach sent."""
    return [l for l in load()["leads"] if l.get("outreach_status") == "pending"]


def purge_dry_run() -> int:
    """Remove dry-run sample leads so --dry-run replays cleanly."""
    db = load()
    before = len(db["leads"])
    db["leads"] = [l for l in db["leads"] if not l.get("dry_run")]
    removed = before - len(db["leads"])
    if removed:
        save(db)
    return removed


def count_sent_today() -> int:
    """How many outreach emails were logged today (see outreach.py)."""
    log_path = os.path.join(PROJECT_DIR, "data", "email_log.json")
    today = time.strftime("%Y-%m-%d")
    if not os.path.exists(log_path):
        return 0
    with open(log_path, "r", encoding="utf-8") as f:
        try:
            log = json.load(f)
        except json.JSONDecodeError:
            return 0
    return int(log.get(today, 0))
