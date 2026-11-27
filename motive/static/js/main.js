// MOTIVE CUSTOMS — shared front-end behaviour (header, menu, reveal, counters, forms)

document.addEventListener('DOMContentLoaded', () => {
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* Header scroll state */
  const header = document.querySelector('.site-header');
  const onScroll = () => { if (header) header.classList.toggle('scrolled', window.scrollY > 40); };
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  /* Mobile menu */
  const toggle = document.querySelector('.nav-toggle');
  const mobileMenu = document.querySelector('.mobile-menu');
  const mobileClose = document.querySelector('.mobile-close');
  const setMenu = (open) => {
    if (!mobileMenu) return;
    mobileMenu.classList.toggle('open', open);
    mobileMenu.setAttribute('aria-hidden', open ? 'false' : 'true');
    if (toggle) toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    document.body.classList.toggle('no-scroll', open);
    if (open && mobileClose) mobileClose.focus();
  };
  if (toggle) toggle.addEventListener('click', () => setMenu(true));
  if (mobileClose) mobileClose.addEventListener('click', () => { setMenu(false); if (toggle) toggle.focus(); });
  document.querySelectorAll('.mobile-menu a').forEach(a => a.addEventListener('click', () => setMenu(false)));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && mobileMenu && mobileMenu.classList.contains('open')) setMenu(false);
  });

  /* Scroll reveal */
  const revealEls = document.querySelectorAll('.reveal');
  if (!reduceMotion && 'IntersectionObserver' in window && revealEls.length) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) { entry.target.classList.add('in'); io.unobserve(entry.target); }
      });
    }, { threshold: 0.12 });
    revealEls.forEach(el => io.observe(el));
  } else {
    revealEls.forEach(el => el.classList.add('in'));
  }

  /* Stat counters (only animate owner-entered numbers) */
  const counters = document.querySelectorAll('[data-count]');
  const animate = (el) => {
    const target = parseInt(el.getAttribute('data-count'), 10);
    const suffix = el.getAttribute('data-suffix') || '';
    if (reduceMotion || isNaN(target)) { el.textContent = (isNaN(target) ? '' : target) + suffix; return; }
    const dur = 1400, start = performance.now();
    const step = (now) => {
      const p = Math.min((now - start) / dur, 1);
      el.textContent = Math.round((1 - Math.pow(1 - p, 3)) * target) + suffix;
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };
  if (counters.length && 'IntersectionObserver' in window) {
    const cio = new IntersectionObserver((entries) => {
      entries.forEach(entry => { if (entry.isIntersecting) { animate(entry.target); cio.unobserve(entry.target); } });
    }, { threshold: 0.4 });
    counters.forEach(c => cio.observe(c));
  } else {
    counters.forEach(animate);
  }

  /* Prevent double submits and show progress text on any form button with data-loading-text */
  document.addEventListener('submit', (e) => {
    const form = e.target;
    if (e.defaultPrevented || !(form instanceof HTMLFormElement)) return;
    const btn = form.querySelector('[data-loading-text]');
    if (!btn) return;
    if (form.dataset.submitting === '1') { e.preventDefault(); return; }
    form.dataset.submitting = '1';
    btn.dataset.label = btn.textContent;
    btn.textContent = btn.getAttribute('data-loading-text');
    btn.setAttribute('aria-busy', 'true');
    // Re-enable if the user comes back via the browser's back button
    window.addEventListener('pageshow', () => {
      form.dataset.submitting = '';
      btn.textContent = btn.dataset.label;
      btn.removeAttribute('aria-busy');
    }, { once: true });
  });

  /* Toast messages from the server auto-dismiss */
  document.querySelectorAll('.toast-stack .toast').forEach((t, i) => {
    setTimeout(() => t.classList.add('out'), 6000 + i * 600);
    t.addEventListener('click', () => t.classList.add('out'));
  });
});
