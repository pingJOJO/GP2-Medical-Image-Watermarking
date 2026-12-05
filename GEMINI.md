---
description: Permanent project rules for GP2 Secure Medical Image Watermarking (The Hashemite University)
---

# GP2 Project Rules — Strict Engineering Constraints

## 1. Strict No-Emoji Policy in Web Application (شرط إلزامي في الإنشاء)
- **NEVER use Unicode emojis, emoticons, pictographs, dingbats, or emoji symbols** anywhere in the web application (`webapp/`):
  - Not in HTML (`index.html`), CSS (`style.css`), JavaScript (`app.js`).
  - Not in FastAPI backend (`server.py`), algorithmic modules (`core/*.py`), JSON API responses, status messages, badges, buttons, alerts, or generated PDF clinical audit reports.
- Use clean text, typographic badges, or crisp minimalist inline SVG icons instead.
- Always keep `webapp/core/no_emoji_guard.py` active on server startup and in automated tests (`test_pipeline.py`) so any accidental emoji blocks startup/build immediately.

## 2. Official Academic Attribution
- **University:** الجامعة الهاشمية (The Hashemite University — HU)
- **Faculty & Department:** كلية الهندسة — قسم هندسة الحاسوب (Faculty of Engineering — Computer Engineering Department)
- **Supervisor:** د. سامر خصاونة (Dr. Samer Khasawneh)
- **Student:** عمر (Omar)
- **Project:** GP2 — Secure Medical Image Watermarking (Non-AI Deterministic 3-Layer Architecture)
