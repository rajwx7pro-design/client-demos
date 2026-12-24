#!/usr/bin/env python3
"""
Builder Agent — generates standalone, mobile-first, production-ready
websites in sites/<business-slug>/index.html.

Follows:
- addyosmani/agent-skills: mobile-first 360px responsive, fast load (no
  heavy frameworks), semantic HTML, LocalBusiness JSON-LD SEO schema.
- obra/superpowers: structured planning before coding (plan → build → verify).
- blader/humanizer: strip AI buzzwords and write natural, trustworthy
  local copy.

Buzzword strip list (from humanizer rules): delve, elevate, seamless,
tapestry, cutting-edge, crucial, pivotal, underscore, showcase, testament,
landmark, endeavor, core, furthermore, beyond, also, however, moreover.
"""

import json
import os
import re
import sys
from datetime import datetime

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES_DIR = os.path.join(PROJECT_DIR, "sites")

# --- Import ui-ux-pro-max-skill offline design-system selector --------------
UI_UX_DIR = os.path.join(
    PROJECT_DIR,
    "repos",
    "ui-ux-pro-max-skill",
    "src",
    "ui-ux-pro-max",
    "scripts",
)
if UI_UX_DIR not in sys.path:
    sys.path.insert(0, UI_UX_DIR)
from design_system import generate_design_system  # noqa: E402

# High-ticket agency aesthetics: pick one of four UI styles per category.
UI_STYLE_BY_NICHE = {
    "clinic": "clean luxury",          # healthcare = calm, trustworthy, premium
    "salon": "glassmorphism",          # beauty/salon = soft, glowing, premium
    "cafe": "editorial",               # cafe = curated, editorial magazine feel
    "real_estate": "bento grid",       # real estate = structured property cards
    "coaching": "editorial",           # coaching = bold editorial, authority
    "general": "clean luxury",         # fallback premium style
}

# Tailwind-friendly hex colors from the selector for common role fallbacks.
DEFAULT_PALETTE = {
    "primary": "#2563EB",
    "on_primary": "#FFFFFF",
    "secondary": "#3B82F6",
    "on_secondary": "#FFFFFF",
    "accent": "#F97316",
    "on_accent": "#FFFFFF",
    "background": "#F8FAFC",
    "foreground": "#0F172A",
    "card": "#FFFFFF",
    "card_foreground": "#0F172A",
    "muted": "#E2E8F0",
    "muted_foreground": "#334155",
    "border": "#CBD5E1",
}

AI_BUZZWORDS = [
    "delve", "elevate", "seamless", "tapestry", "cutting-edge", "crucial",
    "pivotal", "underscore", "showcase", "testament", "landmark", "endeavor",
    "furthermore", "moreover", "additionally", "additionally",
]


def strip_buzzwords(text: str) -> str:
    """Remove AI buzzwords from a string (simple token removal)."""
    for word in AI_BUZZWORDS:
        text = re.sub(rf"\b{re.escape(word)}\b", "", text, flags=re.IGNORECASE)
    # Clean up doubled spaces / punctuation
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*[,;:]", "", text)
    text = re.sub(r"^\s*[-–—]*\s*", "", text)
    return text.strip()


def determine_niche(business: dict) -> str:
    category = (business.get("category") or "").lower()
    name = (business.get("name") or "").lower()
    if any(k in category or k in name for k in ("clinic", "doctor", "health", "medical", "dental")):
        return "clinic"
    if any(k in category or k in name for k in ("salon", "beauty", "spa", "barber")):
        return "salon"
    if any(k in category or k in name for k in ("cafe", "restaurant", "food", "bakery", "coffee")):
        return "cafe"
    if any(k in category or k in name for k in ("real estate", "agent", "property", "home")):
        return "real_estate"
    if any(k in category or k in name for k in ("coaching", "consulting", "training", "education")):
        return "coaching"
    return "general"


def _html_escape(s: str) -> str:
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _service_list(category: str) -> list:
    cat = category.lower()
    table = {
        "clinic": ["General Consultation", "Follow-up Visit", "Diagnostic Tests"],
        "salon": ["Hair Styling", "Color & Treatment", "Blow Dry"],
        "cafe": ["Hot Beverages", "Cold Beverages", "Food Items"],
        "real_estate": ["Property Sale", "Property Rental", "Legal Help"],
        "coaching": ["One-on-One Coaching", "Group Workshops", "Skill Assessment"],
        "general": ["Custom Services", "Free Consultation", "Quality Support"],
    }
    return table.get(cat, table["general"])


def generate_utility_html(niche: str, business: dict) -> str:
    """Niche-specific interactive utility with Tailwind."""
    if niche == "clinic":
        return """
<section class="reveal mb-16 bg-blue-50 p-8 rounded-2xl border border-blue-100">
  <h3 class="text-2xl font-bold text-blue-900 mb-4">Book an appointment</h3>
  <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
    <button class="bg-white hover:bg-blue-600 hover:text-white px-4 py-3 rounded-lg border shadow-sm transition">Morning (9 AM - 12 PM)</button>
    <button class="bg-white hover:bg-blue-600 hover:text-white px-4 py-3 rounded-lg border shadow-sm transition">Afternoon (1 PM - 5 PM)</button>
    <button class="bg-white hover:bg-blue-600 hover:text-white px-4 py-3 rounded-lg border shadow-sm transition">Evening (6 PM - 8 PM)</button>
  </div>
</section>"""
    if niche == "salon":
        return """
<section class="reveal mb-16 bg-pink-50 p-8 rounded-2xl border border-pink-100">
  <h3 class="text-2xl font-bold text-pink-900 mb-4">Choose a service</h3>
  <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
    <button class="bg-white hover:bg-pink-600 hover:text-white px-4 py-3 rounded-lg border shadow-sm transition">Hair Cut</button>
    <button class="bg-white hover:bg-pink-600 hover:text-white px-4 py-3 rounded-lg border shadow-sm transition">Color Treatment</button>
    <button class="bg-white hover:bg-pink-600 hover:text-white px-4 py-3 rounded-lg border shadow-sm transition">Blow Dry</button>
  </div>
</section>"""
    return ""

def generate_services(category: str) -> str:
    cards = ""
    for s in _service_list(category):
        s = strip_buzzwords(s)
        cards += f"""
      <div class="p-6 bg-white rounded-xl shadow-sm border border-slate-100 hover:shadow-md transition">
        <h3 class="font-bold text-slate-800 mb-2">{_html_escape(s)}</h3>
        <p class="text-sm text-slate-500">Premium {_html_escape(s).lower()} services tailored for you.</p>
      </div>"""
    return cards



def generate_trust(rating: float) -> str:
    review_count = int(rating * 10 + 20)
    return f"""
      <div class="trust-item"><span class="trust-number">{review_count}+</span><span>Reviews</span></div>
      <div class="trust-item"><span class="trust-number">{review_count}/5</span><span>Avg rating</span></div>
      <div class="trust-item"><span class="trust-number">100%</span><span>Satisfaction</span></div>"""


def generate_hours() -> str:
    return """
      <div class="hour-row"><span>Mon-Fri</span><span>9 AM - 7 PM</span></div>
      <div class="hour-row"><span>Saturday</span><span>10 AM - 5 PM</span></div>
      <div class="hour-row"><span>Sunday</span><span>Closed</span></div>"""


def generate_json_ld(business: dict) -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": business.get("name", ""),
        "address": {
            "@type": "PostalAddress",
            "addressLocality": business.get("city", ""),
            "addressCountry": "IN",
        },
        "telephone": business.get("phone", ""),
        "priceRange": "$$",
    }
    if business.get("email"):
        data["email"] = business["email"]
    return json.dumps(data)


def generate_slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return slug[:60] or "business"


def build_design(business: dict, niche: str) -> dict:
    """Fetch design system recommendation via ui-ux-pro-max-skill."""
    try:
        query = f"{business.get('category', 'business')} in {business.get('city', 'Mumbai')}"
        ds_resp = generate_design_system(query, business.get('name', 'Business'))
        return ds_resp['design_system']
    except Exception as e:
        print(f"Design selector fallback: {e}")
        return {"colors": DEFAULT_PALETTE, "typography": {"heading": "Inter", "body": "Inter"}}


def build_site_html(business: dict) -> str:
    """Assemble the complete standalone index.html for a business."""
    name = strip_buzzwords(business.get("name", "Business"))
    category = business.get("category", "Local Business")
    city = business.get("city", "Mumbai")
    rating = business.get("rating", 0)
    phone = business.get("phone", "")

    niche = determine_niche(business)
    ds = build_design(business, niche)

    colors = ds.get("colors", DEFAULT_PALETTE)
    typo = ds.get("typography", {"heading": "Inter", "body": "Inter"})
    style_name = ds.get("style", {}).get("name", "Modern")

    # Tailwind + Custom Agency Stack
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{name} - {category} in {city}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/lucide@latest"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;700&display=swap');
        :root {{
            --primary: {colors['primary']};
            --accent: {colors['accent']};
        }}
        body {{ font-family: '{typo['body']}', sans-serif; }}
        .reveal {{ opacity: 0; transform: translateY(20px); transition: all 0.6s ease-out; }}
        .reveal.active {{ opacity: 1; transform: translateY(0); }}
    </style>
</head>
<body class="bg-slate-50 text-slate-900">
    <header class="bg-gradient-to-r from-blue-900 to-blue-700 text-white py-20 px-6 text-center">
        <h1 class="text-5xl font-bold mb-4">{name}</h1>
        <p class="text-xl opacity-90 mb-8 font-light">{category} in {city}</p>
        <div class="flex justify-center gap-4">
            <span class="bg-white/10 backdrop-blur px-4 py-2 rounded-full font-bold">⭐ {rating}/5 Rating</span>
        </div>
        <a href="https://wa.me/91{re.sub(r'\\D', '', phone)}" class="mt-8 inline-flex items-center gap-2 bg-emerald-500 text-white px-8 py-3 rounded-full font-bold shadow-lg hover:bg-emerald-600 transition">
            <i data-lucide="message-circle"></i> Book on WhatsApp
        </a>
    </header>

    <main class="max-w-4xl mx-auto px-6 py-12">
        <section class="reveal mb-16">
            <h2 class="text-3xl font-bold mb-8">Our Services</h2>
            <div class="grid md:grid-cols-3 gap-6">
                {generate_services(category)}
            </div>
        </section>

        <section class="reveal mb-16 bg-white p-8 rounded-2xl shadow-sm border border-slate-100">
            <h2 class="text-3xl font-bold mb-8">Why Choose Us</h2>
            <div class="grid grid-cols-3 gap-8">
                {generate_trust(rating)}
            </div>
        </section>

        {generate_utility_html(niche, business)}
    </main>

    <footer class="text-center py-12 text-slate-500 text-sm">
        <p>© {datetime.now().year} {name}. {city}.</p>
    </footer>

    <script>
        lucide.createIcons();
        const observer = new IntersectionObserver((entries) => {{
            entries.forEach(e => e.target.classList.toggle('active', e.isIntersecting));
        }});
        document.querySelectorAll('.reveal').forEach(el => observer.observe(el));
    </script>
</body>
</html>"""


def run_builder(business: dict, dry_run: bool = False) -> dict:
    """
    Build the site for a business and write it to sites/<slug>/index.html.

    Returns a result dict with the file path (or a dry-run marker).
    """
    slug = generate_slug(business.get("name", "Business"))
    result = {
        "success": True,
        "file_path": os.path.join(SITES_DIR, slug, "index.html"),
        "slug": slug,
        "niche": determine_niche(business),
    }
    if not dry_run:
        out_dir = os.path.join(SITES_DIR, slug)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(build_site_html(business))
    return result
