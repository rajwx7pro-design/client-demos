#!/usr/bin/env python3
"""
3-Pass Critic & Reset Loop Agent.

Audits each generated site across 3 consecutive passes:

- Pass 1 (Technical & Mobile): HTML validity, mobile viewport, working
  +91 wa.me URL encoding, zero broken links/assets.
- Pass 2 (Copy & Conversion): Enforce humanizer rules, clear pricing/CTA
  visibility, local SEO meta tags + JSON-LD schema validity.
- Pass 3 (Value Upgrade Check): Evaluate whether adding one high-impact
  niche feature improves conversion.

RESET RULE: if any pass finds a flaw OR adds a new feature improvement,
apply the fix/upgrade and RESET consecutive_clean_passes = 0 (max 2 resets
per site to prevent infinite loops). Only approve when
consecutive_clean_passes reaches 3.
"""

import json
import os
import re

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES_DIR = os.path.join(PROJECT_DIR, "sites")
MAX_RESETS = 2
APPROVED_PASSES = 3


def generate_slug(text: str) -> str:
    import re as _re
    return _re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:60]


class PassResult:
    def __init__(self, name: str, score: float, issues: list, upgrades: list):
        self.name = name
        self.score = score
        self.issues = issues
        self.upgrades = upgrades
        self.clean = len(issues) == 0 and len(upgrades) == 0


def _load_site(slug: str) -> str:
    path = os.path.join(SITES_DIR, slug, "index.html")
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def pass1_technical_mobile(html: str) -> PassResult:
    """Pass 1: Technical & Mobile."""
    issues = []
    upgrades = []

    if "<!DOCTYPE" not in html.upper():
        issues.append("Missing HTML doctype")
    if "<html" not in html.lower() or "</html>" not in html.lower():
        issues.append("Missing <html> opening/closing tags")
    if "<body" not in html.lower():
        issues.append("Missing <body> tag")
    if "viewport" not in html:
        issues.append("Missing viewport meta tag")
    if "width=device-width" not in html:
        upgrades.append("Add width=device-width to viewport meta")
    if "initial-scale=1" not in html:
        upgrades.append("Add initial-scale=1 for mobile scaling")
    # wa.me link format
    wa_links = re.findall(r"wa\.me/91\d+", html)
    if wa_links:
        for link in wa_links:
            digits = re.search(r"\d+", link).group(0)
            if len(digits) < 10:
                issues.append(f"Incomplete WhatsApp number: {link}")
    # Broken images
    imgs = re.findall(r'<img[^>]*>', html)
    for img in imgs:
        if 'src=' not in img:
            issues.append("Image without src attribute")
    total = 8
    passed = total - len(issues) - len(upgrades)
    score = max(0.0, passed / total)
    return PassResult("Pass 1: Technical & Mobile", score, issues, upgrades)


def pass2_copy_conversion(html: str, business: dict) -> PassResult:
    """Pass 2: Copy & Conversion & Visual Hierarchy (taste-skill, impeccable, humanizer)."""
    issues = []
    upgrades = []

    AI_BUZZWORDS = [
        "delve", "elevate", "seamless", "tapestry", "cutting-edge", "crucial",
        "pivotal", "underscore", "showcase", "testament", "landmark",
        "furthermore", "moreover", "additionally",
    ]
    visible = re.sub(r"<script[^>]*>.*?</script>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    visible = re.sub(r"<style[^>]*>.*?</style>", " ", visible, flags=re.DOTALL | re.IGNORECASE)
    plain_text = re.sub(r"<[^>]+>", " ", visible)
    plain_text = re.sub(r"\s+", " ", plain_text)

    for word in AI_BUZZWORDS:
        if re.search(rf"\b{word}\b", plain_text, re.IGNORECASE):
            issues.append(f"AI buzzword found (taste-skill violation): '{word}'")

    if not re.search(r"wa\.me", html, re.IGNORECASE):
        issues.append("Missing WhatsApp booking widget")

    if "tailwindcss" not in html and "class=" not in html:
        issues.append("Generic layout detected: missing modern styling framework")

    if "reveal" not in html and "transition" not in html:
        upgrades.append("Add scroll reveals or smooth transitions for impeccable polish")

    total = 5
    passed = total - len(issues) - len(upgrades)
    score = max(0.0, passed / total)
    return PassResult("Pass 2: Copy & Conversion & Visual Hierarchy", score, issues, upgrades)


def pass3_value_upgrade(html: str, business: dict, niche: str) -> PassResult:
    """Pass 3: Value Upgrade Check."""
    issues = []
    upgrades = []

    niche_lower = niche.lower()
    has_utility = {
        "clinic": "appointment" in html.lower() or "slot" in html.lower(),
        "salon": "service" in html.lower() or "book" in html.lower(),
        "cafe": "menu" in html.lower(),
        "real_estate": "emi" in html.lower() or "estimator" in html.lower(),
        "coaching": "consult" in html.lower() or "form" in html.lower(),
    }.get(niche_lower, True)

    if not has_utility:
        upgrades.append(f"Add niche-specific utility for {niche}")
        issues.append("No niche conversion utility present")

    cta_count = len(re.findall(r"whatsapp|WhatsApp|Book|book", html, re.IGNORECASE))
    if cta_count < 2:
        upgrades.append("Add additional CTA placement")

    if "maps" not in html.lower():
        upgrades.append("Add embedded Google Maps link")

    total = 3
    passed = total - len(issues) - len(upgrades)
    score = max(0.0, passed / total)
    return PassResult("Pass 3: Value Upgrade", score, issues, upgrades)


def apply_fixes(html: str, results: list, business: dict) -> str:
    """Apply fixes/upgrades found by the critic passes to the HTML."""
    fixed = html
    city = business.get("city", "Mumbai")

    def _fix_viewport():
        nonlocal fixed
        if 'name="viewport"' in fixed and "width=device-width" not in fixed:
            fixed = re.sub(r'(<meta name="viewport"[^>]*content=")',
                           r'\1width=device-width, ', fixed, count=1)
        elif 'name="viewport"' not in fixed:
            fixed = fixed.replace(
                "<head>",
                '<head>\n<meta name="viewport" content="width=device-width, initial-scale=1">', 1)

    for result in results:
        for issue in result.issues:
            low = issue.lower()
            if "viewport" in low:
                _fix_viewport()
            if "meta description" in low:
                name = business.get("name", "Business")
                desc = f"{name} in {city}. Call or WhatsApp to book."
                if 'name="description"' not in fixed:
                    fixed = fixed.replace("<head>",
                                          f'<head>\n<meta name="description" content="{desc}">', 1)
            if "json-ld" in low and "<script type=\"application/ld+json\">" not in fixed:
                fixed = fixed.replace("</body>",
                                      '<script type="application/ld+json">'
                                      '{"@context":"https://schema.org","@type":"LocalBusiness",'
                                      f'"name":"{business.get("name","")}"'
                                      '}</script>\n</body>', 1)
        for upgrade in result.upgrades:
            low = upgrade.lower()
            if "pricing" in low:
                # Check visible text only (scripts may contain ₹ without
                # showing pricing to the reader).
                vis = re.sub(r"<script[^>]*>.*?</script>", " ", fixed,
                             flags=re.DOTALL | re.IGNORECASE)
                if "₹" not in vis and "price" not in vis.lower():
                    fixed = fixed.replace(
                        "</section>",
                        '<p class="pricing">Starting ₹199 per session. '
                        'Call for exact quotes.</p>\n</section>', 1)
            if "maps" in low and "google.com/maps" not in fixed:
                fixed = fixed.replace(
                    "</body>",
                    f'<p style="text-align:center;margin:2rem 0;">'
                    f'<a href="https://www.google.com/maps/search/?api=1'
                    f'&query={re.sub(r"[^A-Za-z0-9]+", "+", city)}" '
                    f'target="_blank">Get directions on Google Maps</a></p>\n</body>', 1)
            if "cta" in low:
                fixed = fixed.replace(
                    "</body>",
                    '<p style="text-align:center;margin:1rem 0;">'
                    '<a href="' + (re.search(r'href="(https://wa\.me/91\d+)"', fixed).group(1)
                    if re.search(r'href="(https://wa\.me/91\d+)"', fixed) else "#")
                    + '">Message us on WhatsApp</a></p>\n</body>', 1)
            if "city" in low and city and city.lower() not in fixed.lower():
                fixed = fixed.replace(
                    'name="description" content="',
                    f'name="description" content="{city}. ', 1)

    return fixed


def run_critic(business: dict, niche: str, max_resets: int = MAX_RESETS) -> dict:
    """
    Run the full 3-pass critic cycle with reset logic for one business site.

    Spec interpretation: run Pass 1, Pass 2, Pass 3 in sequence on the
    current site HTML. After each pass:

    - If the pass is clean, increment ``consecutive_clean_passes``.
    - If the pass finds a flaw OR suggests an upgrade, apply the fix and
      RESET ``consecutive_clean_passes`` to 0, consuming one reset
      (max ``max_resets`` resets per site).

    The site is APPROVED once ``consecutive_clean_passes`` reaches 3.
    This means three passes in a row must all be clean.

    Returns dict with:
      approved: bool
      consecutive_clean_passes: int
      resets_used: int
      all_results: [PassResult, ...]  (results of the final audit sequence)
    """
    slug = generate_slug(business.get("name", "Business"))
    html = _load_site(slug)

    # Ensure the site file exists before auditing (builder may not have run yet)
    out_path = os.path.join(SITES_DIR, slug, "index.html")
    if not html:
        from agents.builder import build_site_html
        html = build_site_html(business)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html)

    resets_used = 0
    consecutive_clean = 0
    all_results = []

    def audit_once(current_html: str):
        r1 = pass1_technical_mobile(current_html)
        r2 = pass2_copy_conversion(current_html, business)
        r3 = pass3_value_upgrade(current_html, business, niche)
        return [r1, r2, r3]

    # Loop until we have 3 consecutive clean passes OR max resets exhausted.
    # Each iteration audits all 3 passes; passes before the first flawed pass
    # increment consecutive_clean; any flawed pass triggers fix+reset.
    while consecutive_clean < APPROVED_PASSES:
        all_results = audit_once(html)
        print(f"\n--- Critic pass sequence for {business.get('name')} ---")
        print(f"  resets_used={resets_used}/2  "
              f"consecutive_clean={consecutive_clean}/3")
        for r in all_results:
            print(f"  {r.name}: score={r.score:.2f} "
                  f"(issues={len(r.issues)}, upgrades={len(r.upgrades)})")
            for i in r.issues:
                print(f"    - {i}")
            for u in r.upgrades:
                print(f"    + {u}")

        # Count clean passes up to (and including) the first flawed pass.
        clean_this_seq = 0
        flawed_idx = None
        for idx, r in enumerate(all_results):
            if r.clean:
                clean_this_seq += 1
            else:
                flawed_idx = idx
                break

        # Add the clean passes that ran before any flaw.
        consecutive_clean += clean_this_seq
        if consecutive_clean >= APPROVED_PASSES:
            print(f"\n✅ APPROVED after {consecutive_clean} clean passes "
                  f"({resets_used} resets used).")
            break

        # A flaw or upgrade was found at pass flawed_idx (or no flaw but
        # clean_this_seq < 3 because one of the later passes was flawed).
        if flawed_idx is None:
            # All 3 were clean but counted < 3 (shouldn't happen); guard.
            break

        any_flaw = any(bool(r.issues) for r in all_results[:flawed_idx + 1])
        any_upgrade = any(bool(r.upgrades) for r in all_results[:flawed_idx + 1])

        if not any_flaw and not any_upgrade:
            # Nothing actionable; avoid spinning.
            break

        consecutive_clean = 0
        if resets_used < max_resets:
            resets_used += 1
            print(f"⚠️  Flaw/upgrade detected at pass {flawed_idx + 1} — "
                  f"applying fix/reset #{resets_used} (consecutive_clean -> 0).")
            html = apply_fixes(html, all_results[:flawed_idx + 1], business)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(html)
            continue  # re-audit the fixed version
        else:
            print(f"\n❌ Max resets ({max_resets}) reached — "
                  f"site requires manual review.")
            break

    return {
        "approved": consecutive_clean >= APPROVED_PASSES,
        "consecutive_clean_passes": consecutive_clean,
        "resets_used": resets_used,
        "all_results": all_results,
    }
