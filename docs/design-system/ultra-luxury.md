# Motive Customs — Ultra-Luxury Metallic Design System

**Phase:** 6.1  
**Status:** Foundation prepared (opt-in). Homepage visuals remain on approved Phase 5.3.x selectors and must not be altered by consuming these utilities until an explicit migration phase.

## Architecture notes

- App root: repository root (`package.json` name `frontend`).
- Theme: `src/theme/ThemeProvider.jsx` + `html[data-theme]` + `localStorage` key `mc-theme`.
- Styles: `src/index.css` (Tailwind v4 `@import` + custom system).
- Do **not** introduce a second theme provider.

---

## 1. Theme tokens (approved existing + Phase 6.1 aliases)

### Approved core tokens (existing)

| Token | Dark | Light |
|---|---|---|
| `--mc-bg` | `#0c0c0e` | `#e8e8e8` |
| `--mc-surface` | `#121215` | `#ececec` |
| `--mc-panel` | `#18181b` | `#f3f3f3` |
| `--mc-elevated` | `#242427` | `#ffffff` |
| `--mc-ink` | `#f5f5f5` | `#161616` |
| `--mc-muted` | `#b8b8bc` | `#505054` |
| `--mc-line` | `rgba(255,255,255,0.07)` | `rgba(0,0,0,0.06)` |
| `--mc-edge` | `1px solid …` | `1px solid …` |

Also preserved: `--mc-accent*`, `--mc-primary*`, `--mc-danger*`, shadow ladder (`--mc-shadow-sm` → `--mc-shadow-float`), radii (`--mc-radius*`), `--btn-primary-*` / `--btn-secondary-*`.

### Phase 6.1 semantic aliases (new)

| Token | Purpose |
|---|---|
| `--mc-metal-edge` | Metallic rim highlight (dark `0.12` / light `0.85` white) |
| `--mc-lux-float` | Approved floating panel elevation for lux surfaces |
| `--mc-radius-panel` | `28px` |
| `--mc-radius-card-premium` | `26px` |
| `--mc-radius-card` | `20px` |
| `--mc-radius-tile` | `18px` |
| `--mc-radius-control` | `14px` |
| `--mc-radius-pill` | `999px` |
| `--mc-control-h` / `-lg` / `-sm` / `-xs` | `48` / `52` / `40` / `36` |
| `--mc-success*` `--mc-warning*` `--mc-info*` | Functional states only (not brand accents) |

---

## 2. Metallic asset variables (new)

Theme-switched via `html[data-theme]`:

| Variable | Maps to asset |
|---|---|
| `--mc-asset-hero` | `hero-background-{light\|dark}.webp` |
| `--mc-asset-product-card` | `product-card-surface-{light\|dark}.webp` |
| `--mc-asset-split` | `workshop-surface-{light\|dark}.webp` |
| `--mc-asset-banner` | `cta-surface-{light\|dark}.webp` |
| `--mc-asset-footer` | `footer-surface-{light\|dark}.webp` |

**Approved existing homepage usage** still hard-references these files inside `.home-hero*`, `.product-card--premium`, `.home-workshop`, `.home-cta`, `.site-footer__panel`. Do not change those selectors for visual parity.

**Guidance:** use variables only on **new** opt-in surfaces (`.mc-lux-*`) or during later page migrations.

---

## 3. Surface variants

### Approved existing (do not restyle casually)

- `.mc-shell`, `.mc-inset-panel`, `.mc-media`, `.mc-card`
- Homepage: `.home-hero*`, `.home-workshop*`, `.home-cta*`, `.product-card--premium`
- Chrome: `.site-header*`, `.site-footer__panel`

### Phase 6.1 opt-in (new)

| Class | Intent |
|---|---|
| `.mc-lux-surface` | Generic metallic/elevated surface |
| `.mc-lux-panel` | Large content panel (`28px`) |
| `.mc-lux-inset` | Recessed calm inset (no metal art) |
| `.mc-lux-hero` | Page hero using `--mc-asset-hero` |
| `.mc-lux-split` | Image/copy split using `--mc-asset-split` |
| `.mc-lux-banner` | Promo/CTA banner using `--mc-asset-banner` |
| `.mc-lux-data-surface` | Dense data / tables (no decorative waves) |
| `.mc-lux-readability` | Soft radial contrast veil over metal |

### Example (future page)

```jsx
<section className="mc-lux-hero">
  <div className="mc-lux-readability page-wrap">
    <p className="mc-type-eyebrow">Services</p>
    <h1 className="mc-type-display">…</h1>
    <p className="mc-type-body">…</p>
  </div>
</section>
```

---

## 4. Typography

Fonts (approved): Cormorant Garamond (editorial), Manrope (UI/admin).

### Opt-in utilities (new)

| Class | Use |
|---|---|
| `.mc-type-display` | Large public heading (~60–68px clamp) |
| `.mc-type-section` | Section heading (~36–42px) |
| `.mc-type-card` | Card heading (~24–28px) |
| `.mc-type-body` | Body 15–16px |
| `.mc-type-eyebrow` | Eyebrow |
| `.mc-type-meta` | Metadata 11–12px |
| `.mc-type-price` | Prices |
| `.mc-type-label` | Form labels |
| `.mc-type-admin-title` | Admin page title 28–32px |
| `.mc-type-admin-section` | Admin section 20–24px |
| `.mc-type-admin-body` | Admin body/table 14px |
| `.mc-type-admin-meta` | Admin metadata 12–13px |
| `.mc-type-admin-stat` | Admin stats 28–32px / 700 |

Homepage typography remains on `.home-*` / `.eyebrow` / `.home-section__title` — do not globally reassign those.

---

## 5. Buttons & controls

### Approved existing

- `.mc-btn`, `.mc-btn-lg`, `.mc-btn-primary`, `.mc-btn-ghost`
- `.mc-chip`, `.mc-badge`, `.mc-theme-toggle`

### Phase 6.1 opt-in extensions

| Class | Use |
|---|---|
| `.mc-btn-cta` | 52px large CTA |
| `.mc-btn-icon` | Circular icon action |
| `.mc-btn-compact` | Compact admin (~40px) |
| `.mc-btn-danger` | Destructive |
| `.mc-status` + `--success\|warning\|info\|danger` | Status pills |

```jsx
<button className="mc-btn mc-btn-primary mc-btn-cta">Get A Quote</button>
<button className="mc-btn mc-btn-ghost mc-btn-compact">Edit</button>
<span className="mc-status mc-status--success">Live</span>
```

---

## 6. Forms

### Approved existing

- `.mc-input`, `select.mc-input`

### Phase 6.1 opt-in

| Class | Use |
|---|---|
| `.mc-field` / `__hint` / `__error` | Field wrapper |
| `.mc-input--lg` / `--sm` | Height variants |
| `.mc-input.is-invalid` / `.is-valid` | Validation |
| `textarea.mc-input` | Textarea |
| `.mc-check` / `.mc-radio` | Checkbox / radio |
| `.mc-switch` + `__thumb` | Switch |
| `.mc-file` | File upload shell |

Never place strong metallic reflections behind input text; prefer `.mc-lux-inset` / elevated calm fills.

---

## 7. Product cards

**Component:** `src/components/ProductCard.jsx`

| Variant | Class | Status |
|---|---|---|
| `default` | `.product-card` | Shop today |
| `premium` | `.product-card--premium` | Homepage catalogue (approved) |

Reuse for Shop in **Phase 6.3** via `variant="premium"` — do not switch in 6.1.

---

## 8. Admin foundation (opt-in)

Prepared for **Phase 6.6** migration. Existing `.admin-*` pages unchanged.

| Class | Use |
|---|---|
| `.mc-admin-shell` | Generic admin card |
| `.mc-admin-sidebar-surface` | Metallic sidebar treatment |
| `.mc-admin-stat-card` | Dashboard stats |
| `.mc-admin-table-surface` | Dense lists/tables (no waves) |
| `.mc-admin-login-surface` | Login panel metal banner |
| `.mc-admin-empty` / `loading` / `error` | States |

Admin priorities: readability, density, clear controls — avoid decorative waves on table rows.

---

## 9. Breakpoints

Documented system: `sm 640` · `md 768` · `lg 1024` · `xl 1280`  
Container: `.page-wrap` max-width **1440px**.

---

## 10. Migration checklist for later phases

1. Prefer opt-in `.mc-lux-*` / `.mc-type-*` on non-homepage pages.
2. Reuse asset variables instead of hard-coding URLs on new work.
3. Keep homepage `.home-*` / premium card CSS intact unless a dedicated regression-tested change is approved.
4. Admin: adopt foundation classes incrementally in Phase 6.6 without changing auth/CRUD.

---

## Quick CSS usage

```css
.my-future-panel {
  /* Prefer composing classes in JSX; this is for rare one-offs */
  border-radius: var(--mc-radius-panel);
  border: 1px solid var(--mc-metal-edge);
  box-shadow: var(--mc-lux-float);
  background-image: var(--mc-asset-split);
  background-size: cover;
}
```
