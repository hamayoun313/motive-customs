/* Motive Customs — staff dashboard behaviour (progressive enhancement only). */
(function () {
  "use strict";

  // Sidebar drawer on small screens
  const side = document.querySelector("[data-dash-side]");
  const scrim = document.querySelector(".dash-scrim");
  const burger = document.querySelector("[data-dash-open]");
  function setSide(open) {
    if (!side) return;
    side.classList.toggle("open", open);
    if (scrim) scrim.hidden = !open;
    if (burger) burger.setAttribute("aria-expanded", String(open));
    if (open) { const a = side.querySelector("a"); if (a) a.focus(); }
  }
  document.querySelectorAll("[data-dash-open]").forEach((b) => b.addEventListener("click", () => setSide(true)));
  document.querySelectorAll("[data-dash-close]").forEach((b) => b.addEventListener("click", () => setSide(false)));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") setSide(false); });

  // Confirmation prompts for destructive actions
  document.addEventListener("submit", (e) => {
    const form = e.target;
    const msg = form.getAttribute("data-confirm");
    if (msg && !window.confirm(msg)) { e.preventDefault(); return; }
    const btn = e.submitter;
    if (btn && btn.dataset.confirm && !window.confirm(btn.dataset.confirm)) { e.preventDefault(); return; }
    if (!e.defaultPrevented && !form.hasAttribute("data-no-lock")) {
      form.querySelectorAll("button[type=submit]").forEach((b) => {
        setTimeout(() => { b.disabled = true; }, 0);
      });
    }
  });

  // Select-all checkboxes for bulk actions
  document.querySelectorAll("[data-select-all]").forEach((master) => {
    const name = master.getAttribute("data-select-all");
    master.addEventListener("change", () => {
      document.querySelectorAll(`input[type=checkbox][name="${name}"]`).forEach((c) => { c.checked = master.checked; });
    });
  });

  // Inline formsets: add rows from the <template>
  document.querySelectorAll("[data-formset]").forEach((wrap) => {
    const prefix = wrap.dataset.prefix;
    const total = wrap.querySelector(`input[name="${prefix}-TOTAL_FORMS"]`);
    const tpl = wrap.querySelector("[data-formset-template]");
    const rows = wrap.querySelector("[data-formset-rows]");
    const add = wrap.querySelector("[data-formset-add]");
    if (!total || !tpl || !rows || !add) return;
    add.addEventListener("click", () => {
      const idx = parseInt(total.value, 10) || 0;
      const html = tpl.innerHTML.replace(/__prefix__/g, String(idx));
      rows.insertAdjacentHTML("beforeend", html);
      total.value = String(idx + 1);
      const first = rows.lastElementChild && rows.lastElementChild.querySelector("input, select, textarea");
      if (first) first.focus();
    });
  });

  // Stock adjust: toggle helper text between "add/remove" and "set to"
  document.querySelectorAll("[data-adjust-form]").forEach((form) => {
    const mode = form.querySelector("select[name=mode]");
    const qty = form.querySelector("input[name=qty]");
    if (!mode || !qty) return;
    const sync = () => { qty.placeholder = mode.value === "set" ? "New count" : "+/- qty"; qty.min = mode.value === "set" ? "0" : ""; };
    mode.addEventListener("change", sync);
    sync();
  });

  document.querySelectorAll("[data-print]").forEach((b) => b.addEventListener("click", () => window.print()));
  document.querySelectorAll("[data-autosubmit]").forEach((el) => {
    el.addEventListener("change", () => { if (el.form) el.form.requestSubmit ? el.form.requestSubmit() : el.form.submit(); });
  });

  // Copy-to-clipboard buttons
  document.querySelectorAll("[data-copy]").forEach((b) => {
    b.addEventListener("click", () => {
      const text = b.getAttribute("data-copy");
      if (navigator.clipboard) {
        navigator.clipboard.writeText(text).then(() => {
          const old = b.textContent; b.textContent = "Copied"; setTimeout(() => { b.textContent = old; }, 1400);
        });
      }
    });
  });
})();
