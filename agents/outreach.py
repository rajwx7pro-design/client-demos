#!/usr/bin/env python3
"""
Deployer & Dual Outreach Agent.

- Deploys approved sites/<business-slug>/ to GitHub Pages (git subtree/
  gh-pages branch) to generate a live preview URL.
- If the business has an email: uses googleworkspace/cli (`gws`) to send a
  short, humanized outreach email from SENDER_EMAIL with the live demo URL,
  enforcing a strict limit of max DAILY_EMAIL_CAP (15) emails/day with
  randomized 90-180s delays.
- If the business only has a phone/WhatsApp number: generates a personalized,
  non-spammy WhatsApp pitch and appends it to sites/outreach_queue.html with a
  1-tap "Send on WhatsApp" button (https://wa.me/91<number>?text=<encoded_pitch>)
  so the user can send it manually on Android.
"""

import json
import os
import random
import re
import subprocess
import time
import urllib.parse

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES_DIR = os.path.join(PROJECT_DIR, "sites")
QUEUE_FILE = os.path.join(SITES_DIR, "outreach_queue.html")
EMAIL_LOG = os.path.join(PROJECT_DIR, "data", "email_log.json")

WAIT_MIN = 90
WAIT_MAX = 180


def generate_slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:60]


def _phone_digits(phone: str) -> str:
    """Return the 10-digit Indian mobile number (strip country code)."""
    digits = re.sub(r"\D", "", phone or "")
    # Remove leading 91 country code if present
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    return digits


def deploy_to_github_pages(slug: str, repo_name: str = "local-web-agency") -> str:
    """
    Deploy a generated site to GitHub Pages using git subtree on the
    gh-pages branch. Returns the live preview URL (or an empty string on
    failure, e.g. when running in dry-run without a git repo).
    """
    business_dir = os.path.join(SITES_DIR, slug)
    if not os.path.exists(business_dir):
        print(f"  ✗ Site directory not found: {business_dir}")
        return ""

    original_dir = os.getcwd()
    try:
        # The repo root for gh-pages lives wherever GITHUB_PAGES_REPO points.
        # In practice this is the local clone of the GitHub Pages repo.
        repo_dir = os.path.abspath(repo_name)
        if not os.path.isdir(repo_dir):
            # Not a local checkout — attempt subtree push from here if git repo exists
            repo_dir = PROJECT_DIR

        os.chdir(repo_dir)

        # Ensure we're in a git repo
        check = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"],
                               capture_output=True, text=True)
        if check.returncode != 0:
            print(f"  ✗ Not a git repository: {repo_dir}")
            return ""

        # Stage and push the sites/<slug> folder via git subtree to gh-pages
        cmds = [
            ["git", "add", "sites/" + slug],
            ["git", "commit", "-m", f"Deploy site for {slug}", "--no-verify"],
            ["git", "subtree", "push", "--prefix", "sites", "origin", "gh-pages"],
        ]
        for cmd in cmds:
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0 and "nothing to commit" not in (res.stdout + res.stderr):
                print(f"  ✗ Command failed: {' '.join(cmd)}")
                print(f"    {res.stderr.strip()[:200]}")
                return ""
        print(f"  ✓ Pushed {slug} to gh-pages")

        repo = repo_name.split("/")[-1]
        owner = repo_name.split("/")[0] if "/" in repo_name else "user"
        preview_url = f"https://{owner}.github.io/{repo}/sites/{slug}/index.html"
        print(f"  ✓ Preview URL: {preview_url}")
        return preview_url

    except Exception as exc:
        print(f"  ✗ Deploy failed: {exc}")
        return ""
    finally:
        os.chdir(original_dir)


def humanized_pitch(business: dict, demo_url: str, channel: str) -> str:
    """Build a short, humanized outreach pitch for email or WhatsApp.

    Follows blader/humanizer rules: no buzzwords, no sales language, no
    "delve/elevate/seamless", plain trustworthy local copy.
    """
    name = business.get("name", "your business")
    city = business.get("city", "your area")
    cat = (business.get("category") or "").lower()
    is_clinic = any(k in cat or k in name.lower() for k in ("clinic", "health", "medical", "dental"))
    is_salon = any(k in cat or k in name.lower() for k in ("salon", "beauty", "spa", "barber"))
    is_cafe = any(k in cat or k in name.lower() for k in ("cafe", "restaurant", "food", "bakery"))
    is_realty = any(k in cat or k in name.lower() for k in ("real estate", "property", "agent"))

    if is_clinic:
        benefit = "so patients can book an appointment straight from their phones"
    elif is_salon:
        benefit = "so clients can see your services and pick a slot on WhatsApp"
    elif is_cafe:
        benefit = "so people nearby can find your menu and directions"
    elif is_realty:
        benefit = "so buyers can estimate EMIs and see your listings"
    else:
        benefit = "so people nearby can find your services and contact you easily"

    if channel == "email":
        return f"""Hi {name},

I'm Raj from a local web design agency. I noticed {name} in {city} doesn't have a website yet.

I made a small, mobile-friendly site for you {benefit}. You can see it here: {demo_url}

It has your contact number, hours, and a WhatsApp button. No cost to look at it.

If you like it, reply and I'll send the files over.

Raj
Local Web Design Agency"""

    # WhatsApp: short, non-spammy, personal
    return (
        f"Hi, this is Raj from a local web design agency. I saw {name} in {city} "
        f"and made a simple site {benefit}. Preview: {demo_url} — if it's useful, "
        f"reply and I'll send the files. No pressure."
    )


def send_email_outreach(business: dict, demo_url: str, env: dict,
                        dry_run: bool = False) -> dict:
    """Send an outreach email via gws (googleworkspace/cli)."""
    email = business.get("email", "")
    if not email:
        return {"sent": False, "reason": "no_email"}

    sender = env.get("SENDER_EMAIL", "rajkwwork@gmail.com")
    cap = int(env.get("DAILY_EMAIL_CAP", "15"))
    from agents.leads_db import count_sent_today
    if count_sent_today() >= cap:
        print(f"  ✗ Daily email cap reached ({cap}). Skipping.")
        return {"sent": False, "reason": "daily_cap_reached"}

    subject = f"A quick site idea for {business.get('name', 'your business')}"
    body = humanized_pitch(business, demo_url, "email")

    if dry_run:
        print(f"  [dry-run] Would email {email} via gws:")
        print(f"    Subject: {subject}")
        print(f"    Body: {body[:120]}...")
        return {"sent": False, "dry_run": True, "to": email,
                "subject": subject, "body": body}

    # Call googleworkspace/cli to send the email.
    cmd = [
        "gws", "gmail", "+send",
        "--to", email,
        "--subject", subject,
        "--body", body,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode == 0:
            print(f"  ✓ Email sent to {email}")
            # randomized delay between emails
            delay = random.randint(WAIT_MIN, WAIT_MAX)
            print(f"  ⏱  Waiting {delay}s before next email...")
            time.sleep(delay)
            return {"sent": True, "to": email, "subject": subject,
                    "delay_seconds": delay}
        print(f"  ✗ gws failed: {res.stderr.strip()[:200]}")
        return {"sent": False, "reason": "gws_failed", "stderr": res.stderr}
    except FileNotFoundError:
        print("  ✗ gws CLI not installed. Install from github.com/googleworkspace/cli.")
        return {"sent": False, "reason": "gws_not_found"}
    except Exception as exc:
        print(f"  ✗ Email error: {exc}")
        return {"sent": False, "reason": str(exc)}


def _ensure_queue_file() -> None:
    if os.path.exists(QUEUE_FILE):
        return
    os.makedirs(os.path.dirname(QUEUE_FILE), exist_ok=True)
    header = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>WhatsApp Outreach Queue</title>
<style>
  * { margin:0; padding:0; box-sizing:border-box; }
  body { font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
         background:#0f172a; color:#f1f5f9; padding:1rem; min-height:100vh; }
  h1 { color:#10b981; font-size:1.4rem; margin-bottom:1rem; }
  .wa-item { background:#1e293b; margin:.6rem 0; padding:.9rem;
             border-radius:10px; border-left:4px solid #3b82f6; }
  .wa-button { display:inline-block; padding:.55rem 1rem; background:#25d366;
               color:#052e16; border-radius:20px; font-weight:700;
               text-decoration:none; margin-right:.6rem; }
  .wa-business { font-weight:600; display:block; margin-bottom:.4rem; }
  .wa-city { color:#94a3b8; font-size:.85rem; }
  .wa-pitch { color:#cbd5e1; font-size:.85rem; margin:.5rem 0; white-space:pre-wrap; }
</style>
</head>
<body>
<h1>WhatsApp Outreach Queue</h1>
<p style="color:#94a3b8;font-size:.85rem;margin-bottom:1rem;">
Tap the green button to open WhatsApp with the pitch pre-filled, then send.</p>
"""
    with open(QUEUE_FILE, "w", encoding="utf-8") as f:
        f.write(header + "</body>\n</html>\n")


def append_to_outreach_queue(business: dict, pitch: str, demo_url: str) -> str:
    """Append a 1-tap WhatsApp card to sites/outreach_queue.html."""
    _ensure_queue_file()
    digits = _phone_digits(business.get("phone", ""))
    encoded = urllib.parse.quote(pitch)
    wa_url = f"https://wa.me/91{digits}?text={encoded}" if digits else ""

    name = business.get("name", "Business")
    city = business.get("city", "")
    card = f"""
<div class="wa-item">
  <span class="wa-business">{name}</span>
  <span class="wa-city">{city}</span>
  <p class="wa-pitch">{pitch}</p>
  <a href="{wa_url}" target="_blank" rel="noopener" class="wa-button">Send on WhatsApp</a>
  <a href="{demo_url}" target="_blank" rel="noopener" style="color:#93c5fd;font-size:.85rem;">View demo</a>
</div>
"""
    with open(QUEUE_FILE, "r", encoding="utf-8") as f:
        content = f.read()
    if name not in content:
        content = content.replace("</body>", card + "</body>")
        with open(QUEUE_FILE, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"  ✓ Added {name} to outreach_queue.html")
    else:
        print(f"  ~ {name} already in outreach queue")
    return wa_url


def run_outreach(business: dict, demo_url: str, mode: str,
                 repo_name: str = "local-web-agency", env: dict | None = None,
                 dry_run: bool = False) -> dict:
    """Run email or WhatsApp outreach for one business."""
    env = env or {}
    if mode == "email":
        return send_email_outreach(business, demo_url, env, dry_run=dry_run)

    if mode == "whatsapp":
        pitch = humanized_pitch(business, demo_url, "whatsapp")
        wa_url = append_to_outreach_queue(business, pitch, demo_url)
        if dry_run:
            print(f"  [dry-run] WhatsApp pitch for {business.get('name')}:")
            print(f"    {pitch[:120]}...")
        return {"success": True, "mode": "whatsapp", "wa_url": wa_url}

    return {"success": False, "reason": "unknown_mode"}
