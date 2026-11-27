/* MOTIVE CUSTOMS — storefront interactions.
   Everything here is progressive enhancement: every form also works without JavaScript.
   Prices shown in the browser are display-only; the server recalculates everything. */
(function () {
  'use strict';

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var money = new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD' });
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function csrf() {
    var m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
    if (m) return decodeURIComponent(m[1]);
    var input = $('input[name=csrfmiddlewaretoken]');
    return input ? input.value : '';
  }
  function post(url, data) {
    var body = data instanceof FormData ? data : new FormData();
    if (!(data instanceof FormData)) Object.keys(data || {}).forEach(function (k) { body.append(k, data[k]); });
    return fetch(url, {
      method: 'POST', body: body, credentials: 'same-origin',
      headers: { 'X-CSRFToken': csrf(), 'Accept': 'application/json' }
    }).then(function (r) { return r.json().then(function (j) { j._ok = r.ok; return j; }); });
  }

  /* ---------- Toasts ---------- */
  function toast(message, kind) {
    var stack = $('.toast-stack');
    if (!stack) {
      stack = document.createElement('div');
      stack.className = 'toast-stack'; stack.setAttribute('role', 'status'); stack.setAttribute('aria-live', 'polite');
      document.body.appendChild(stack);
    }
    var t = document.createElement('div');
    t.className = 'toast toast-' + (kind || 'success');
    t.textContent = message;
    stack.appendChild(t);
    setTimeout(function () { t.classList.add('out'); }, 4500);
    setTimeout(function () { t.remove(); }, 5200);
  }

  /* ---------- Focus trap helper for drawers / dialogs ---------- */
  var lastFocus = null;
  function trap(container, e) {
    if (e.key !== 'Tab') return;
    var f = $$('a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])', container)
      .filter(function (el) { return el.offsetParent !== null; });
    if (!f.length) return;
    if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
    else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
  }

  /* ---------- Cart drawer ---------- */
  var drawer = $('[data-cart-drawer]'), scrim = $('[data-cart-scrim]');
  var cartPaths = { data: '/cart/data/', update: '/cart/update/', remove: '/cart/remove/' };

  function setCount(n) {
    $$('[data-cart-count]').forEach(function (el) { el.textContent = n; el.hidden = !n; });
  }

  function renderCart(data) {
    if (!drawer) return;
    setCount(data.count || 0);
    var box = $('[data-cart-lines]', drawer);
    var tpl = document.getElementById('cart-line-tpl');
    box.innerHTML = '';
    if (!data.lines || !data.lines.length) {
      box.innerHTML = '<div class="drawer-empty"><p>Your cart is empty.</p><a class="btn btn-outline" href="/shop/">Browse The Shop</a></div>';
    } else {
      data.lines.forEach(function (l) {
        var node = tpl.content.firstElementChild.cloneNode(true);
        $$('[data-f=link]', node).forEach(function (a) { a.href = l.url; });
        var img = $('[data-f=img]', node);
        if (l.image) img.src = l.image; else img.remove();
        $('[data-f=name]', node).textContent = l.name;
        $('[data-f=variant]', node).textContent = l.variant && l.variant !== 'Default' ? l.variant : '';
        $('[data-f=qty]', node).textContent = l.qty;
        $('[data-f=total]', node).textContent = money.format(l.line_total);
        node.dataset.item = l.id; node.dataset.qty = l.qty;
        box.appendChild(node);
      });
    }
    (data.problems || []).forEach(function (p) {
      var n = document.createElement('p'); n.className = 'drawer-problem'; n.textContent = p; box.prepend(n);
    });
    $('[data-cart-subtotal]', drawer).textContent = money.format(data.total || 0);
    $$('.drawer-foot .btn', drawer).forEach(function (b) { b.hidden = !(data.lines && data.lines.length); });
  }

  function loadCart() {
    return fetch(cartPaths.data, { credentials: 'same-origin', headers: { Accept: 'application/json' } })
      .then(function (r) { return r.json(); }).then(renderCart)
      .catch(function () { toast('Could not load your cart. Please refresh.', 'error'); });
  }

  function openCart() {
    if (!drawer) return;
    lastFocus = document.activeElement;
    scrim.hidden = false;
    drawer.classList.add('open');
    drawer.setAttribute('aria-hidden', 'false');
    document.body.classList.add('no-scroll');
    drawer.focus();
    loadCart();
  }
  function closeCart() {
    if (!drawer || !drawer.classList.contains('open')) return;
    drawer.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
    scrim.hidden = true;
    document.body.classList.remove('no-scroll');
    if (lastFocus) lastFocus.focus();
  }

  if (drawer) {
    // The cart page itself is the fallback; only intercept when not already on it.
    $$('[data-cart-open]').forEach(function (a) {
      a.addEventListener('click', function (e) {
        if (location.pathname === '/cart/' || location.pathname.indexOf('/checkout') === 0) return;
        e.preventDefault(); openCart();
      });
    });
    $('[data-cart-close]', drawer).addEventListener('click', closeCart);
    scrim.addEventListener('click', closeCart);
    drawer.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeCart(); trap(drawer, e); });
    $('[data-cart-lines]', drawer).addEventListener('click', function (e) {
      var btn = e.target.closest('[data-act]');
      if (!btn) return;
      var line = btn.closest('.drawer-line');
      var id = line.dataset.item, qty = parseInt(line.dataset.qty, 10);
      var act = btn.getAttribute('data-act');
      btn.disabled = true;
      var req = act === 'remove' || (act === 'dec' && qty <= 1)
        ? post(cartPaths.remove, { item: id })
        : post(cartPaths.update, { item: id, quantity: act === 'inc' ? qty + 1 : qty - 1 });
      req.then(function (data) {
        renderCart(data);
        if (!data._ok) toast(data.message || 'Could not update cart.', 'error');
      }).catch(function () { btn.disabled = false; toast('Network error — please try again.', 'error'); });
    });
  }

  /* ---------- Add to cart ---------- */
  $$('form[data-add-to-cart]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      if (!drawer) return;
      e.preventDefault();
      var btn = $('button[type=submit]', form);
      var label = btn.textContent;
      btn.disabled = true; btn.textContent = 'Adding…';
      post(form.action, new FormData(form)).then(function (data) {
        btn.disabled = false; btn.textContent = label;
        if (data._ok) { setCount(data.count); openCart(); renderCart(data); }
        else toast(data.message || 'Could not add to cart.', 'error');
      }).catch(function () {
        btn.disabled = false; btn.textContent = label;
        form.submit();
      });
    });
    // Variant price display
    var priceEl = $('[data-price]');
    $$('input[name=variant][data-price]', form).forEach(function (r) {
      r.addEventListener('change', function () {
        if (!priceEl || !r.checked) return;
        var now = parseFloat(r.dataset.price), was = parseFloat(r.dataset.regular);
        priceEl.innerHTML = '';
        if (was > now) {
          var s = document.createElement('s'); s.className = 'price-was'; s.textContent = money.format(was);
          var n = document.createElement('span'); n.className = 'price-now'; n.textContent = money.format(now);
          priceEl.append(s, ' ', n);
        } else {
          priceEl.textContent = money.format(now);
        }
      });
    });
  });

  /* ---------- Quantity steppers ---------- */
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-qty-inc],[data-qty-dec],[data-qty="1"],[data-qty="-1"]');
    if (!b) return;
    var wrap = b.parentElement, input = $('input[type=number]', wrap);
    if (!input) return;
    var delta = b.hasAttribute('data-qty-inc') || b.getAttribute('data-qty') === '1' ? 1 : -1;
    var min = parseInt(input.min || '1', 10), max = parseInt(input.max || '50', 10);
    var v = Math.min(max, Math.max(min, (parseInt(input.value, 10) || min) + delta));
    if (String(v) !== input.value) {
      input.value = v;
      input.dispatchEvent(new Event('change', { bubbles: true }));
    }
  });

  /* ---------- Auto-submit selects / inputs ---------- */
  var autoTimer;
  document.addEventListener('change', function (e) {
    var el = e.target.closest('[data-autosubmit]');
    if (!el || !el.form) return;
    clearTimeout(autoTimer);
    autoTimer = setTimeout(function () { el.form.submit(); }, el.tagName === 'SELECT' ? 0 : 500);
  });

  /* ---------- Vehicle selector (dependent dropdowns) ---------- */
  function fill(select, items, placeholder, current) {
    select.innerHTML = '';
    var o = document.createElement('option'); o.value = ''; o.textContent = placeholder; select.appendChild(o);
    items.forEach(function (it) {
      var opt = document.createElement('option');
      opt.value = it.value; opt.textContent = it.label;
      if (String(it.value) === String(current)) opt.selected = true;
      select.appendChild(opt);
    });
    select.disabled = !items.length;
  }
  function getJSON(url) {
    return fetch(url, { credentials: 'same-origin', headers: { Accept: 'application/json' } }).then(function (r) { return r.json(); });
  }
  $$('[data-vehicle-selector]').forEach(function (form) {
    var make = $('[data-vs=make]', form), model = $('[data-vs=model]', form);
    var year = $('[data-vs=year]', form), gen = $('[data-vs=gen]', form);
    var gens = [];
    function loadModels(cur) {
      if (!make.value) { fill(model, [], '2. Model'); fill(year, [], '3. Year'); fill(gen, [], '4. Generation (optional)'); return Promise.resolve(); }
      model.disabled = true;
      return getJSON('/vehicles/options/?make=' + encodeURIComponent(make.value)).then(function (d) {
        fill(model, d.models.map(function (m) { return { value: m.slug, label: m.name }; }), '2. Model', cur);
      });
    }
    function loadYears(curYear, curGen) {
      if (!model.value) { fill(year, [], '3. Year'); fill(gen, [], '4. Generation (optional)'); return; }
      getJSON('/vehicles/options/?make=' + encodeURIComponent(make.value) + '&model=' + encodeURIComponent(model.value)).then(function (d) {
        gens = d.generations;
        fill(year, d.years.map(function (y) { return { value: y, label: y }; }), d.years.length ? '3. Year' : 'Years not listed', curYear);
        filterGens(curGen);
      });
    }
    function filterGens(cur) {
      var y = parseInt(year.value, 10);
      var list = gens.filter(function (g) { return !y || (g.start <= y && (!g.end || g.end >= y)); });
      fill(gen, list.map(function (g) { return { value: g.id, label: g.name }; }), list.length ? '4. Generation (optional)' : 'No generations listed', cur);
      if (list.length === 1 && y) gen.value = list[0].id;
    }
    make.addEventListener('change', function () { loadModels(); fill(year, [], '3. Year'); fill(gen, [], '4. Generation (optional)'); });
    model.addEventListener('change', function () { loadYears(); });
    year.addEventListener('change', function () { filterGens(gen.value); });
    form.addEventListener('submit', function () {
      // Drop empty params for clean URLs
      [model, year, gen].forEach(function (s) { if (!s.value) s.disabled = true; });
    });
    if (make.value) {
      loadModels(model.dataset.current).then(function () {
        if (model.value) loadYears(year.dataset.current, gen.dataset.current);
      });
    }
  });

  /* ---------- Search overlay + suggestions ---------- */
  var overlay = $('[data-search-overlay]');
  if (overlay) {
    var input = $('[data-search-input]', overlay), box = $('[data-search-suggest]', overlay);
    var openSearch = function () {
      lastFocus = document.activeElement;
      overlay.hidden = false; document.body.classList.add('no-scroll');
      setTimeout(function () { input.focus(); }, 30);
    };
    var closeSearch = function () {
      overlay.hidden = true; document.body.classList.remove('no-scroll');
      if (lastFocus) lastFocus.focus();
    };
    $$('[data-search-open]').forEach(function (b) { b.addEventListener('click', openSearch); });
    $('[data-search-close]', overlay).addEventListener('click', closeSearch);
    overlay.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeSearch(); });
    overlay.addEventListener('click', function (e) { if (e.target === overlay) closeSearch(); });
    var timer, seq = 0;
    input.addEventListener('input', function () {
      clearTimeout(timer);
      var q = input.value.trim();
      if (q.length < 2) { box.innerHTML = ''; return; }
      timer = setTimeout(function () {
        var mine = ++seq;
        getJSON('/search/suggest/?q=' + encodeURIComponent(q)).then(function (d) {
          if (mine !== seq) return;
          box.innerHTML = '';
          function group(title, items, render) {
            if (!items.length) return;
            var g = document.createElement('div'); g.className = 'suggest-group';
            var h = document.createElement('div'); h.className = 'suggest-title'; h.textContent = title; g.appendChild(h);
            items.forEach(function (it) { g.appendChild(render(it)); });
            box.appendChild(g);
          }
          function link(it, extra) {
            var a = document.createElement('a'); a.href = it.url; a.className = 'suggest-item';
            if (it.image) { var im = document.createElement('img'); im.src = it.image; im.alt = ''; a.appendChild(im); }
            var s = document.createElement('span'); s.textContent = it.name; a.appendChild(s);
            if (extra) { var p = document.createElement('small'); p.textContent = extra; a.appendChild(p); }
            return a;
          }
          group('Products', d.products, function (p) { return link(p, p.price ? money.format(p.price) : 'Quote'); });
          group('Vehicles', d.vehicles, function (v) { return link(v); });
          group('Categories', d.categories, function (c) { return link(c); });
          if (!box.children.length) box.innerHTML = '<p class="suggest-empty">No quick matches — press Enter to search everything.</p>';
        }).catch(function () { box.innerHTML = ''; });
      }, 200);
    });
  }

  /* ---------- Shop filters drawer (mobile) ---------- */
  var filters = $('[data-filters]');
  if (filters) {
    var fo = $('[data-filters-open]'), fc = $('[data-filters-close]', filters);
    if (fo) fo.addEventListener('click', function () { filters.classList.add('open'); document.body.classList.add('no-scroll'); fc.focus(); });
    if (fc) fc.addEventListener('click', function () { filters.classList.remove('open'); document.body.classList.remove('no-scroll'); if (fo) fo.focus(); });
  }

  /* ---------- Product gallery, zoom & lightbox ---------- */
  var lightbox = $('[data-lightbox]');
  function openLightbox(src, alt) {
    if (!lightbox) return;
    lastFocus = document.activeElement;
    var img = $('[data-lightbox-img]', lightbox);
    img.src = src; img.alt = alt || '';
    lightbox.hidden = false; document.body.classList.add('no-scroll');
    $('[data-lightbox-close]', lightbox).focus();
  }
  if (lightbox) {
    var closeLb = function () { lightbox.hidden = true; document.body.classList.remove('no-scroll'); if (lastFocus) lastFocus.focus(); };
    $('[data-lightbox-close]', lightbox).addEventListener('click', closeLb);
    lightbox.addEventListener('click', function (e) { if (e.target === lightbox) closeLb(); });
    lightbox.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeLb(); trap(lightbox, e); });
  }
  var gallery = $('[data-gallery]');
  if (gallery) {
    var main = $('[data-gallery-main]', gallery), stage = $('[data-zoom]', gallery);
    $$('[data-gallery-thumb]', gallery).forEach(function (t) {
      t.addEventListener('click', function () {
        if (!main) return;
        main.src = t.dataset.src; main.alt = t.dataset.alt || ''; main.dataset.full = t.dataset.full;
        stage.classList.toggle('is-contain', t.dataset.fit === 'contain');
        $$('[data-gallery-thumb]', gallery).forEach(function (o) { o.classList.toggle('active', o === t); });
      });
    });
    var zb = $('[data-zoom-open]', gallery);
    if (zb && main) zb.addEventListener('click', function () { openLightbox(main.dataset.full || main.src, main.alt); });
    if (stage && main && !reduceMotion && window.matchMedia('(hover: hover)').matches) {
      stage.addEventListener('mousemove', function (e) {
        var r = stage.getBoundingClientRect();
        main.style.transformOrigin = ((e.clientX - r.left) / r.width * 100) + '% ' + ((e.clientY - r.top) / r.height * 100) + '%';
        stage.classList.add('zooming');
      });
      stage.addEventListener('mouseleave', function () { stage.classList.remove('zooming'); });
    }
  }
  $$('[data-gallery-lightbox]').forEach(function (g) {
    g.addEventListener('click', function (e) {
      var b = e.target.closest('[data-lightbox-src]');
      if (b) openLightbox(b.dataset.lightboxSrc, ($('img', b) || {}).alt);
    });
  });

  /* ---------- Before / after slider ---------- */
  $$('[data-ba]').forEach(function (fig) {
    var range = $('[data-ba-range]', fig);
    var set = function (v) { fig.style.setProperty('--pos', v + '%'); };
    range.addEventListener('input', function () { set(range.value); });
    set(range.value);
  });

  /* ---------- Wishlist ---------- */
  $$('[data-wishlist]').forEach(function (b) {
    b.addEventListener('click', function () {
      post('/account/wishlist/toggle/', { product: b.dataset.wishlist, next: location.pathname }).then(function (d) {
        if (d.login_url) { location.href = d.login_url; return; }
        var saved = !!d.saved;
        b.setAttribute('aria-pressed', saved ? 'true' : 'false');
        var svg = $('svg', b);
        b.textContent = saved ? ' Saved' : ' Save';
        if (svg) b.prepend(svg);
        toast(saved ? 'Saved to your wishlist.' : 'Removed from your wishlist.');
      }).catch(function () { toast('Please sign in to save products.', 'error'); });
    });
  });

  /* ---------- Checkout: live delivery & totals ---------- */
  var co = $('[data-checkout]');
  if (co) {
    var addrBlock = $('[data-address-block]', co), billingFields = $('[data-billing-fields]', co);
    var same = $('input[name=billing_same]', co);
    var syncBilling = function () { if (billingFields && same) billingFields.hidden = same.checked; };
    if (same) { same.addEventListener('change', syncBilling); syncBilling(); }
    var syncAddress = function () {
      var r = $('input[name=shipping_method_id]:checked', co);
      if (addrBlock) addrBlock.hidden = !(r && r.dataset.needsAddress === '1');
    };
    var quoteTimer;
    var requote = function () {
      clearTimeout(quoteTimer);
      quoteTimer = setTimeout(function () {
        var r = $('input[name=shipping_method_id]:checked', co);
        post(co.dataset.quoteUrl, {
          email: (co.elements.email || {}).value || '',
          state: (co.elements.shipping_state || {}).value || '',
          postcode: (co.elements.shipping_postcode || {}).value || '',
          method: r ? r.value : ''
        }).then(function (d) {
          if (d.error) return;
          var t = function (k) { return $('[data-t=' + k + ']', co); };
          t('subtotal').textContent = money.format(d.subtotal);
          t('discount').textContent = '−' + money.format(d.discount);
          t('discount').closest('div').hidden = !(parseFloat(d.discount) > 0);
          t('shipping').textContent = d.selected ? (parseFloat(d.shipping) ? money.format(d.shipping) : 'Free') : '—';
          t('total').textContent = money.format(d.total);
          if (t('tax')) t('tax').textContent = money.format(d.tax);
          var box = $('[data-ship-options]', co), cur = d.selected;
          box.innerHTML = '';
          if (!d.options.length) {
            box.innerHTML = '<p class="notice notice-warn">No delivery method is available for this address. Please <a href="/quote/?service=freight">request a freight quote</a> or contact us.</p>';
          }
          d.options.forEach(function (o) {
            var l = document.createElement('label'); l.className = 'ship-option';
            var i = document.createElement('input'); i.type = 'radio'; i.name = 'shipping_method_id'; i.value = o.id;
            i.dataset.needsAddress = o.needs_address ? '1' : '0'; i.checked = String(o.id) === String(cur);
            var body = document.createElement('span'); body.className = 'ship-option-body';
            var n = document.createElement('span'); n.className = 'ship-option-name'; n.textContent = o.name; body.appendChild(n);
            [o.description, o.eta, o.note].forEach(function (txt) {
              if (!txt) return; var s = document.createElement('span'); s.className = 'ship-option-desc'; s.textContent = txt; body.appendChild(s);
            });
            var c = document.createElement('span'); c.className = 'ship-option-cost';
            c.textContent = parseFloat(o.cost) ? money.format(o.cost) : 'Free';
            l.append(i, body, c); box.appendChild(l);
          });
          var submit = $('button[type=submit]', co);
          if (submit) submit.disabled = !d.options.length;
          syncAddress();
        });
      }, 350);
    };
    co.addEventListener('change', function (e) {
      if (e.target.name === 'shipping_method_id') { syncAddress(); requote(); }
      else if (['shipping_state', 'shipping_postcode', 'email'].indexOf(e.target.name) > -1) requote();
    });
    syncAddress();
  }

  /* ---------- Checkout complete: poll for webhook confirmation ---------- */
  var poll = $('[data-order-poll]');
  if (poll && poll.dataset.paid !== '1') {
    var tries = 0;
    var tick = function () {
      tries++;
      getJSON(poll.dataset.orderPoll).then(function (d) {
        if (d.payment_status === 'paid') {
          $('[data-state=paid]', poll).hidden = false;
          $('[data-state=pending]', poll).hidden = true;
          return;
        }
        if (tries === 10) { var slow = $('[data-state-slow]', poll); if (slow) slow.hidden = false; }
        if (tries < 40) setTimeout(tick, tries < 10 ? 2000 : 5000);
      }).catch(function () { if (tries < 40) setTimeout(tick, 5000); });
    };
    setTimeout(tick, 1500);
  }
})();
