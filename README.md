---
name: local-web-agency-pipeline
description: Complete autonomous local web-design agency pipeline for Termux
metadata:
  type: project
---

## Overview

Autonomous pipeline for local web-design agency on Android Termux. Scrapes Google Maps businesses via Apify, generates mobile-first websites, runs 3-pass critic with reset loop, and deploys with dual outreach (email via gws or WhatsApp queue).

## Key Files

| Component | File |
|---|---|
| Lead database & dedup | `data/leads.json` |
| Scout agent | `agents/scout.py` |
| Builder agent | `agents/builder.py` |
| 3-Pass critic & reset loop | `agents/critic.py` |
| Deployer & dual outreach | `agents/outreach.py` |
| Orchestrator & CLI | `main.py` + `.env.example` |

## Pipeline Flow

1. **Scout**: Scrape Google Maps → filter by rating >= 3.8, no-website/IG/FB only, valid contact → store in `leads.json` (dedup by place_id)
2. **Builder**: Generate standalone `sites/<slug>/index.html` with hero, services grid, trust highlights, working hours, niche utility, JSON-LD, wa.me CTA, Google Maps link
3. **Critic**: 3-pass audit (technical/mobile → copy/conversion → value upgrade) with reset logic — max 2 resets per site, approved at 3 consecutive clean passes
4. **Deployer**: GitHub Pages deployment via git subtree to gh-pages branch
5. **Outreach**: 
   - Email (gws): humanized pitch, 15/day cap, 90-180s randomized delays
   - WhatsApp: 1-tap "Send" button in `sites/outreach_queue.html`

## Running

```bash
# Dry-run (no Apify credits, no real emails)
python main.py --dry-run

# Live run (needs APIFY_TOKEN in .env)
python main.py --area "Kandivali, Mumbai" --limit 5
```