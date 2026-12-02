# Motive Customs

Premium automotive customization website and shop administration panel for **Motive Customs** (Dandenong, VIC).

This repository is the **React frontend**. The Django REST API lives in a separate project:

```text
Frontend  →  D:\Rahbin\motive-customs
Backend   →  D:\Rahbin\Motive_Customs_Backend
```

---

## Table of contents

1. [Overview](#overview)
2. [Tech stack](#tech-stack)
3. [Architecture](#architecture)
4. [Public website](#public-website)
5. [Admin panel](#admin-panel)
6. [Local development](#local-development)
7. [Environment variables](#environment-variables)
8. [Production build](#production-build)
9. [Deployment](#deployment)
10. [Security checklist](#security-checklist)
11. [Scripts & QA](#scripts--qa)
12. [Troubleshooting](#troubleshooting)

---

## Overview

| Area | Description |
|------|-------------|
| **Public site** | Marketing pages, shop catalogue, product details, customise wizard, contact & quote forms |
| **Admin SPA** | Token-authenticated panel for products, leads, sale bar, and bulk discounts |
| **Design system** | Ultra-Luxury metallic Light / Dark themes, Cormorant Garamond + Manrope |
| **API** | Django + DRF (catalogue, leads, auth, media uploads) |

Status after Phase 7.5 QA: **frontend complete with documented limitations** — see `docs/final-frontend-qa-report.md`.

---

## Tech stack

### Frontend (this repo)

- React 19 + React Router 7
- Vite 8
- Tailwind CSS v4 + custom design tokens (`src/index.css`)
- Theme via `html[data-theme]` and `localStorage` key `mc-theme`

### Backend (separate repo)

- Django 5.2 + Django REST Framework
- Token authentication (`rest_framework.authtoken`)
- SQLite (default) or PostgreSQL
- Pillow (product image uploads)
- Email via Resend SMTP or console backend

---

## Architecture

```text
Browser
  │
  ├─ Public SPA  (/ , /shop , /quote , …)
  ├─ Admin SPA   (/admin/*)  ← React (NOT Django admin)
  │
  └─ API calls   /api/*  + media  /media/*
         │
         ▼
   Django backend  (default local: 127.0.0.1:8765)
         │
         ├─ Catalogue & site settings
         ├─ Leads (contact / quote / customise)
         ├─ Auth (login / logout / me)
         └─ Uploads → MEDIA_ROOT
```

### Important path rules

| Path | Owner |
|------|--------|
| `/admin/*` | **React** shop admin SPA |
| `/manage/*` | Legacy alias → redirects to `/admin/*` |
| `http://BACKEND/admin/` | Django built-in admin (fallback) |
| `/api/*` | Django REST API |
| `/media/*` | Django uploaded files |
| `/images/*` | Stock photos from frontend `images/` (build) |

Locally, Vite proxies `/api` and `/media` to Django. It does **not** proxy `/admin` (that would break the React admin).

---

## Public website

| Route | Page | Notes |
|-------|------|--------|
| `/` | Home | Hero, services teaser, featured products, CTAs |
| `/services` | Services | Five services; links to `/quote?service={id}` |
| `/shop` | Shop | Category filters, prices, sale badges, Request Price |
| `/shop/:slug` | Product details | Photos, pricing, enquire → quote prefill |
| `/customise` | Customise wizard | 4 steps: Car → Upgrades → Style → Details |
| `/about` | About | Brand story |
| `/contact` | Contact | Shop info + message form → lead |
| `/quote` | Quote | Prefill from service or product query params |
| `*` (unknown) | Redirect | Sends visitors to `/` |

### Forms (create leads)

| Form | Lead source (typical) |
|------|------------------------|
| Contact | `contact` |
| Quote | `quote` or `product-inquiry` |
| Customise | customise payload |

Submissions call `POST /api/leads/`. Notifications are handled by the backend (Resend / SMTP / console).

---

## Admin panel

### Access URLs

| Environment | URL |
|-------------|-----|
| Local (canonical) | `http://localhost:5173/admin/login` |
| Local (legacy) | `http://localhost:5173/manage/login` → redirects to `/admin/login` |
| Production | `https://YOUR_DOMAIN/admin/login` |
| Django fallback | `http://127.0.0.1:8765/admin/` |

### Admin routes

| Route | Screen | Capabilities |
|-------|--------|--------------|
| `/admin/login` | Login | Username / password → DRF token |
| `/admin` | Dashboard | Live stats: products, visible, open leads, sale bar |
| `/admin/products` | Products | Search, category filter, hide/feature, edit, delete |
| `/admin/products/new` | Add product | Create catalogue item |
| `/admin/products/:slug` | Edit product | Fields, image upload, visibility, featured |
| `/admin/leads` | Leads | Open / Handled / All; mark handled; delete |
| `/admin/settings` | Sale & Settings | Sale bar, currency, bulk sale % / clear |

### How authentication works

1. User signs in at `/admin/login`.
2. Frontend posts to `POST /api/auth/login/`.
3. Backend returns a DRF **Token**.
4. Token is stored in `localStorage` under `mc_admin_token`.
5. Admin API calls send `Authorization: Token <token>`.
6. Sign out calls logout and clears the token.

Protected React admin routes require a valid session; unauthenticated users are sent to login.

### Creating / resetting the superuser

Credentials are **Django superusers** in the backend database — not hardcoded in the frontend (the login form only pre-fills username `admin`).

From the backend repo:

```bash
cd D:\Rahbin\Motive_Customs_Backend
.\.venv\Scripts\Activate.ps1

# Create default superuser if none exists
python manage.py ensure_admin

# Or custom credentials
python manage.py ensure_admin --username YOUR_USER --password "YOUR_STRONG_PASSWORD" --email you@example.com

# Change password for an existing user
python manage.py changepassword admin
```

Local defaults are documented in the backend file `ADMIN.txt`.  
**Change the password before any public deploy.**

### Admin feature map

| Module | What you can do |
|--------|------------------|
| **Dashboard** | Overview counts + quick links |
| **Products** | Full catalogue CRUD, feature/hide, image path or upload |
| **Leads** | Review Contact / Quote / Customise enquiries |
| **Sale & Settings** | Site-wide sale bar text/link, currency, apply/clear sale % |

---

## Local development

### Prerequisites

- Node.js 20+ (recommended)
- Python 3.11+
- Backend virtualenv with `requirements.txt` installed

### 1. Start the API

```bash
cd D:\Rahbin\Motive_Customs_Backend
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py ensure_admin
python manage.py runserver 127.0.0.1:8765
```

> Port **8000** is often reserved by Windows Hyper-V. Use **8765** locally.

Health check:

```text
http://127.0.0.1:8765/api/health/
```

### 2. Start the frontend

```bash
cd D:\Rahbin\motive-customs
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

### Dev proxy map

| Browser path | Proxied to |
|--------------|------------|
| `/api/*` | `http://127.0.0.1:8765/api/*` |
| `/media/*` | `http://127.0.0.1:8765/media/*` |

---

## Environment variables

### Frontend (this repo)

Copy `.env.example` → `.env` when needed.

| Variable | When to set | Example |
|----------|-------------|---------|
| `VITE_API_BASE` | Production builds that call the API on another origin | `https://api.yourdomain.com/api` |

If unset, the app uses relative `/api` (correct when the same host reverse-proxies API, or when using the Vite proxy in development).

Build-time example:

```bash
# PowerShell
$env:VITE_API_BASE="https://api.yourdomain.com/api"
npm run build
```

### Backend (Motive_Customs_Backend)

See `.env.example` in the backend repo. Critical keys for deploy:

| Variable | Purpose |
|----------|---------|
| `DJANGO_SECRET_KEY` | Strong unique secret |
| `DJANGO_DEBUG` | Must be `False` in production |
| `DJANGO_ALLOWED_HOSTS` | Your API hostnames |
| `CORS_ALLOWED_ORIGINS` | Your frontend origin(s) |
| `POSTGRES_*` | Optional; omit to keep SQLite |
| `RESEND_API_KEY` / SMTP | Lead email notifications |
| `LEAD_NOTIFY_EMAIL` | Inbox for new leads |
| `DEFAULT_FROM_EMAIL` | Verified sender domain |

Example CORS for a Vercel frontend + API subdomain:

```env
CORS_ALLOWED_ORIGINS=https://www.yourdomain.com,https://yourdomain.com
```

---

## Production build

```bash
cd D:\Rahbin\motive-customs
npm ci
npm run lint
npm run build
```

Output: `dist/`

Includes:

- Bundled JS / CSS
- `public/` assets (metallic WebP surfaces, etc.)
- Copied stock `images/` → `dist/images/`

SPA fallback files already present:

- `vercel.json` — rewrites non-API routes to `index.html`
- `public/_redirects` — Netlify-style SPA fallback

Preview locally:

```bash
npm run preview
```

> Preview still needs the API reachable (proxy or `VITE_API_BASE`).

---

## Deployment

Motive Customs needs **two deployables**: frontend static hosting + Django API/media.

### Recommended layout

```text
https://www.yourdomain.com        → Frontend (Vercel / Netlify / CDN)
https://api.yourdomain.com        → Django API + /media
```

**or** same origin with a reverse proxy:

```text
https://www.yourdomain.com/       → Frontend
https://www.yourdomain.com/api/   → Django
https://www.yourdomain.com/media/ → Django media
```

Same-origin proxy is simplest for cookies/CORS and keeps `VITE_API_BASE` unset (`/api`).

---

### A) Frontend — Vercel

1. Push this repo to GitHub.
2. Import the project in Vercel.
3. Build settings:

| Setting | Value |
|---------|--------|
| Framework | Vite |
| Build command | `npm run build` |
| Output directory | `dist` |
| Install command | `npm ci` |

4. Environment (if API is on another origin):

| Name | Value |
|------|--------|
| `VITE_API_BASE` | `https://api.yourdomain.com/api` |

5. Deploy. Confirm SPA routes (`/shop/...`, `/admin/login`) load after refresh (`vercel.json` rewrites).

6. Backend CORS must allow the Vercel URL(s).

---

### B) Frontend — Netlify

1. Build command: `npm run build`
2. Publish directory: `dist`
3. SPA fallback: `public/_redirects` is copied into `dist`
4. Set `VITE_API_BASE` in Netlify env if needed

---

### C) Frontend — any static host / Nginx

```nginx
server {
  server_name www.yourdomain.com;
  root /var/www/motive-customs/dist;
  index index.html;

  location /api/ {
    proxy_pass http://127.0.0.1:8765/api/;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
  }

  location /media/ {
    proxy_pass http://127.0.0.1:8765/media/;
  }

  location / {
    try_files $uri $uri/ /index.html;
  }
}
```

---

### D) Backend — production outline

From `Motive_Customs_Backend`:

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # or source .venv/bin/activate
pip install -r requirements.txt
# For production you typically also need: gunicorn, whitenoise, psycopg (if Postgres)

cp .env.example .env
# Edit .env: SECRET_KEY, DEBUG=False, ALLOWED_HOSTS, CORS, DB, email

python manage.py migrate
python manage.py ensure_admin --username admin --password "REPLACE_ME"
python manage.py collectstatic --noinput
```

Run with a process manager (examples):

```bash
# Linux / VPS
gunicorn config.wsgi:application --bind 0.0.0.0:8765

# Or behind Railway / Render / Fly.io / a VPS + Nginx
```

Serve **media** persistently (volume or object storage). Do not rely on ephemeral containers without a media volume.

Suggested hosts for the API:

- Railway / Render / Fly.io / DigitalOcean Droplet / AWS Lightsail

---

### Post-deploy smoke checklist

- [ ] `GET /api/health/` returns JSON
- [ ] Home / Shop load products
- [ ] Product detail images load (`/images/...` or `/media/...`)
- [ ] Contact / Quote submit creates a lead (test inbox)
- [ ] `/admin/login` works with production credentials
- [ ] Dashboard shows real counts
- [ ] Light / Dark theme persists after refresh
- [ ] Direct open of `/admin/products` and `/shop/some-slug` works (SPA fallback)
- [ ] Sale bar / settings save (admin)
- [ ] Change default admin password

---

## Security checklist

Before going live:

1. **Replace** default admin password (`MotiveAdmin123!` is for local use only).
2. Set a long random `DJANGO_SECRET_KEY`.
3. Set `DJANGO_DEBUG=False`.
4. Restrict `DJANGO_ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS`.
5. Use HTTPS everywhere (frontend + API).
6. Prefer PostgreSQL in production over SQLite.
7. Do not commit `.env`, tokens, or `ADMIN.txt` passwords to public repos.
8. Keep Resend / SMTP keys only on the server.
9. Confirm media uploads are not world-writable beyond what the app needs.

---

## Scripts & QA

### Frontend

| Command | Description |
|---------|-------------|
| `npm run dev` | Dev server + `/api` & `/media` proxy |
| `npm run build` | Production build → `dist/` |
| `npm run preview` | Preview `dist/` |
| `npm run lint` | Oxlint |

### Docs & artifacts

| Path | Contents |
|------|----------|
| `docs/final-frontend-qa-report.md` | Phase 7.5 final QA report |
| `artifacts/final-qa/` | Representative screenshots |

---

## Repository layout

```text
motive-customs/
├── artifacts/                 # QA screenshots
├── docs/                      # Frontend QA reports
├── images/                    # Stock photos & logos → /images/...
├── public/                    # Metallic WebP surfaces, _redirects, favicon
├── src/
│   ├── admin/                 # Admin SPA (login, dashboard, products, leads, settings)
│   ├── components/            # Layout, ProductCard, Reveal, …
│   ├── pages/                 # Public pages
│   ├── theme/                 # ThemeProvider
│   ├── api.js                 # Public API client
│   ├── App.jsx                # Routes
│   └── index.css              # Design system + responsive + motion
├── index.html
├── package.json
├── vercel.json                # SPA rewrites for Vercel
├── vite.config.js
└── README.md
```

### Image URLs

| On disk | URL |
|---------|-----|
| `images/logo.jpg` | `/images/logo.jpg` |
| `images/stock/hero-car.jpg` | `/images/stock/hero-car.jpg` |
| `public/hero-background-dark.webp` | `/hero-background-dark.webp` |
| Backend upload | `/media/products/...` |

---

## Troubleshooting

| Symptom | Likely fix |
|---------|------------|
| Shop empty / API errors | Start Django on `8765`; open `/api/health/` |
| Admin login fails | Run `ensure_admin`; confirm API reachable; check CORS in production |
| Images 404 | Confirm `images/stock/` exists; rebuild so `dist/images` is populated |
| `/admin` shows blank after deploy | SPA rewrite missing — use `vercel.json` / `_redirects` / Nginx `try_files` |
| Admin hits Django HTML instead of React | You opened the **backend** `/admin/`; use the **frontend** `/admin/login` |
| Emails not arriving | Configure Resend/SMTP on backend; verify sender domain |
| CORS blocked in browser | Add frontend origin to `CORS_ALLOWED_ORIGINS` |
| Wrong API host after deploy | Rebuild with correct `VITE_API_BASE` |

---

## License / ownership

Private project for Motive Customs. Do not publish credentials, customer leads, or production secrets.

---

## Next step: deploy

1. Confirm backend `.env` production values + strong admin password.  
2. Deploy Django API with HTTPS, migrations, static/media.  
3. Deploy this frontend (`npm run build`) to Vercel/Netlify/Nginx.  
4. Set CORS (and `VITE_API_BASE` if cross-origin).  
5. Run the [post-deploy smoke checklist](#post-deploy-smoke-checklist).

When you are ready, say which host you want for **frontend** and **backend** (e.g. Vercel + Railway) and we can wire the exact deploy steps next.
