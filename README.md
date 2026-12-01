# Motive Customs — Frontend

React + Vite frontend for Motive Customs.  
This repository is **frontend only**. The Django API lives in a separate project:

`D:\Rahbin\Motive_Customs_Backend`

---

## Stack

- React 19 + React Router 7
- Vite 8
- Tailwind CSS v4 + design tokens in `src/index.css`
- Light / dark themes

---

## Folder layout

```text
motive-customs/          ← this repo (frontend)
├── images/              ← stock photos & logos (served as /images/...)
│   ├── logo.jpg
│   └── stock/
├── public/              ← other static files (/logo.jpg, favicons)
├── src/                 ← React app
├── index.html
├── package.json
├── vite.config.js       ← proxies /api to Django :8765
└── README.md
```

### Image URLs

Keep stock photos in the root **`images/`** folder.

| File on disk | URL in the app |
| --- | --- |
| `images/logo.jpg` | `/images/logo.jpg` |
| `images/stock/hero-car.jpg` | `/images/stock/hero-car.jpg` |
| `public/logo.jpg` | `/logo.jpg` |

`imageUrl()` in `src/api.js` turns API paths like `images/stock/photo.jpg` into `/images/stock/photo.jpg`.

Vite serves `images/` in development and copies it into `dist/images` on build.

---

## Connect to the backend

1. Start Django from the backend repo on port **8765**:

```bash
cd D:\Rahbin\Motive_Customs_Backend
.\.venv\Scripts\Activate.ps1
python manage.py runserver 127.0.0.1:8765
```

2. Health check:

```text
http://127.0.0.1:8765/api/health/
```

3. Start this frontend:

```bash
cd D:\Rahbin\motive-customs
npm install
npm run dev
```

4. Open:

```text
http://localhost:5173
```

Vite proxies:

| Frontend path | Backend |
| --- | --- |
| `/api/*` | `http://127.0.0.1:8765/api/*` |
| `/admin/*` | Django admin |
| `/media/*` | Uploaded media |

Optional env (usually leave unset locally):

```env
# .env — only if you bypass the Vite proxy
# VITE_API_BASE=http://127.0.0.1:8765/api
```

Backend CORS should allow:

```env
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

### Shop admin

```text
http://localhost:5173/manage/login
```

Default credentials are documented in the backend `ADMIN.txt`.

---

## Scripts

| Command | Description |
| --- | --- |
| `npm run dev` | Dev server + API proxy |
| `npm run build` | Production build → `dist/` |
| `npm run preview` | Preview production build |
| `npm run lint` | Oxlint |

---

## Routes

### Public

| Path | Page |
| --- | --- |
| `/` | Home |
| `/services` | Services |
| `/shop` | Shop |
| `/shop/:slug` | Product details |
| `/customise` | Configurator |
| `/about` | About |
| `/contact` | Contact |
| `/quote` | Quote |

### Admin

| Path | Page |
| --- | --- |
| `/manage/login` | Login |
| `/manage` | Dashboard |
| `/manage/products` | Products |
| `/manage/products/:slug` | Edit product |
| `/manage/leads` | Leads |
| `/manage/settings` | Sale & settings |

---

## Production build

```bash
npm run build
```

Output: `dist/` (includes copied `images/`).

For production, either:

- reverse-proxy `/api` and `/media` to Django from the same origin, or
- set `VITE_API_BASE` at build time to the public API URL.

---

## Pushing to GitHub

This folder is the frontend git root (`.git` is here).

```bash
git status
git add .
git commit -m "Flatten frontend to repo root and keep images/ for stock assets"
git push
```

Ignored locally (see `.gitignore`): `node_modules/`, `dist/`, `.env`, leftover `backend/`, etc.

---

## Troubleshooting

**Shop empty / API errors**  
Start the backend on `8765`, then confirm `http://localhost:5173/api/health/` returns JSON.

**Images 404**  
Confirm files exist under `images/stock/` and that you are using URLs like `/images/stock/...`.

**Wrong backend port**  
Update the proxy `target` in `vite.config.js` to match your Django port.
