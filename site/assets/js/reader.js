
/* ============================================================
   Flipbook reader — PDF.js (canvas) με ξεφύλλισμα σελίδας.
   Τρέχον τεύχος, τουριστικός οδηγός και κάθε τεύχος αρχείου
   διαβάζονται μέσα στο site· δίπλα υπάρχει πάντα λήψη PDF.
   Τα PDF φορτώνονται μόνο όταν ο reader πλησιάσει στην οθόνη.
   ============================================================ */
(function () {
  "use strict";
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var PDFJS_BASE = "https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/";
  var pdfjsPromise = null;

  function loadPdfJs() {
    if (window.pdfjsLib) return Promise.resolve(window.pdfjsLib);
    if (pdfjsPromise) return pdfjsPromise;
    pdfjsPromise = new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = PDFJS_BASE + "build/pdf.min.js";
      s.onload = function () {
        if (!window.pdfjsLib) { reject(new Error("pdf.js")); return; }
        window.pdfjsLib.GlobalWorkerOptions.workerSrc = PDFJS_BASE + "build/pdf.worker.min.js";
        resolve(window.pdfjsLib);
      };
      s.onerror = function () { pdfjsPromise = null; reject(new Error("pdf.js load")); };
      document.head.appendChild(s);
    });
    return pdfjsPromise;
  }

  /* --- Λήψη PDF ως αρχείο (fetch -> blob), ώστε το κουμπί να
         κατεβάζει πραγματικά και cross-origin PDF --- */
  function downloadPdf(url, filename, btn) {
    var old = btn ? btn.innerHTML : "";
    if (btn) { btn.disabled = true; btn.textContent = "Κατεβαίνει…"; }
    fetch(url).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.blob();
    }).then(function (blob) {
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = filename || "oktonia.pdf";
      document.body.appendChild(a);
      a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 4000);
    }).catch(function () {
      window.open(url, "_blank", "noopener");
    }).then(function () {
      if (btn) { btn.disabled = false; btn.innerHTML = old; }
    });
  }
  document.querySelectorAll("[data-pdf-download]").forEach(function (a) {
    a.addEventListener("click", function (e) {
      e.preventDefault();
      downloadPdf(a.getAttribute("href"), a.getAttribute("data-filename"), a);
    });
  });

  function el(html) {
    var t = document.createElement("template");
    t.innerHTML = html.trim();
    return t.content.firstElementChild;
  }

  function Flipbook(root) {
    this.root = root;
    this.url = root.getAttribute("data-pdf") || "";
    this.filename = root.getAttribute("data-filename") || "oktonia.pdf";
    this.title = root.getAttribute("data-title") || "Έντυπο";
    this.aspect = parseFloat(root.getAttribute("data-aspect")) || 0.707;
    this.pdf = null; this.task = null; this.numPages = 0;
    this.pagePtW = 595; this.views = []; this.viewIdx = 0;
    this.single = true; this.zoom = 1; this.flipping = false;
    this.cache = new Map(); this.pending = new Map();
    this.generation = 0; this.started = false; this.ready = false;
    this.build();
    this.layout();
    var self = this;
    window.addEventListener("resize", function () {
      clearTimeout(self._rz);
      self._rz = setTimeout(function () { self.onResize(); }, 180);
    });
    if ("IntersectionObserver" in window && !root.hasAttribute("data-dynamic")) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) { io.disconnect(); self.load(); }
        });
      }, { rootMargin: "240px 0px", threshold: 0.02 });
      io.observe(root);
    }
  }

  Flipbook.prototype.build = function () {
    var self = this;
    this.root.innerHTML = "";
    this.stage = el(
      '<div class="fb-stage">' +
        '<div class="fb-scroll" tabindex="0" role="region" aria-label="' +
          this.title + ' — ξεφυλλίστε με τα βέλη, σύρσιμο ή τα κουμπιά">' +
          '<div class="fb-wrap"><div class="fb-book is-single">' +
            '<div class="fb-page fb-left is-empty"><canvas></canvas></div>' +
            '<div class="fb-page fb-right is-empty"><canvas></canvas></div>' +
            '<div class="fb-spine"></div>' +
            '<div class="fb-leaf">' +
              '<div class="fb-face fb-front"><canvas></canvas><div class="fb-shade"></div></div>' +
              '<div class="fb-face fb-back"><canvas></canvas><div class="fb-shade"></div></div>' +
            '</div>' +
          '</div></div>' +
        '</div>' +
        '<button class="fb-side fb-side--prev" type="button" aria-label="Προηγούμενη σελίδα" disabled>‹</button>' +
        '<button class="fb-side fb-side--next" type="button" aria-label="Επόμενη σελίδα" disabled>›</button>' +
        '<div class="fb-status"><div class="fb-status-card">' +
          '<strong></strong><p></p>' +
          '<div class="fb-progress" hidden><i></i></div>' +
          '<button class="btn btn--primary fb-status-btn" type="button"></button>' +
        '</div></div>' +
      '</div>');
    this.controls = el(
      '<div class="fb-controls">' +
        '<button class="fb-btn fb-prev" type="button" disabled>‹ Προηγούμενη</button>' +
        '<div class="fb-pageinfo"><output aria-live="polite">—</output>' +
          '<input type="range" min="1" max="1" step="1" value="1" disabled ' +
          'aria-label="Μετάβαση σε σελίδα"></div>' +
        '<button class="fb-btn fb-next" type="button" disabled>Επόμενη ›</button>' +
        '<div class="fb-zoom">' +
          '<button class="fb-btn fb-btn--icon fb-zoom-out" type="button" aria-label="Σμίκρυνση" disabled>−</button>' +
          '<output>100%</output>' +
          '<button class="fb-btn fb-btn--icon fb-zoom-in" type="button" aria-label="Μεγέθυνση" disabled>+</button>' +
        '</div>' +
        '<button class="fb-btn fb-btn--download fb-download" type="button">↓ Λήψη PDF</button>' +
      '</div>' +
      '');
    this.hint = el('<p class="fb-hint">Ξεφυλλίστε με σύρσιμο, κλικ στις άκρες της σελίδας ή τα βέλη του πληκτρολογίου. Με τη μεγέθυνση μπορείτε να σύρετε για να δείτε λεπτομέρειες.</p>');
    this.root.appendChild(this.stage);
    this.root.appendChild(this.controls);
    this.root.appendChild(this.hint);

    var q = function (sel) { return self.root.querySelector(sel); };
    this.scrollEl = q(".fb-scroll"); this.wrapEl = q(".fb-wrap"); this.bookEl = q(".fb-book");
    this.leftEl = q(".fb-left"); this.rightEl = q(".fb-right"); this.leafEl = q(".fb-leaf");
    this.frontEl = q(".fb-front"); this.backEl = q(".fb-back");
    this.statusEl = q(".fb-status"); this.statusTitle = q(".fb-status strong");
    this.statusText = q(".fb-status p"); this.progressEl = q(".fb-progress");
    this.progressBar = q(".fb-progress i"); this.statusBtn = q(".fb-status-btn");
    this.prevBtns = [q(".fb-prev"), q(".fb-side--prev")];
    this.nextBtns = [q(".fb-next"), q(".fb-side--next")];
    this.output = q(".fb-pageinfo output"); this.slider = q(".fb-pageinfo input");
    this.zoomOut = q(".fb-zoom-out"); this.zoomIn = q(".fb-zoom-in");
    this.zoomLabel = q(".fb-zoom output");

    this.prevBtns.forEach(function (b) { b.addEventListener("click", function () { self.go(-1); }); });
    this.nextBtns.forEach(function (b) { b.addEventListener("click", function () { self.go(1); }); });
    this.zoomIn.addEventListener("click", function () { self.setZoom(1); });
    this.zoomOut.addEventListener("click", function () { self.setZoom(-1); });
    q(".fb-download").addEventListener("click", function () {
      downloadPdf(self.url, self.filename, this);
    });
    this.slider.addEventListener("input", function () {
      self.output.textContent = "Σελίδα " + this.value + " / " + self.numPages;
    });
    this.slider.addEventListener("change", function () { self.jumpTo(parseInt(this.value, 10)); });
    this.statusBtn.addEventListener("click", function () { self.load(true); });
    this.scrollEl.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") { e.preventDefault(); self.go(1); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); self.go(-1); }
      else if (e.key === "Home") { e.preventDefault(); self.jumpTo(1); }
      else if (e.key === "End") { e.preventDefault(); self.jumpTo(self.numPages); }
      else if (e.key === "+" || e.key === "=") { self.setZoom(1); }
      else if (e.key === "-") { self.setZoom(-1); }
    });
    /* Σύρσιμο + κλικ στις άκρες */
    var px = null, py = null;
    this.scrollEl.addEventListener("pointerdown", function (e) { px = e.clientX; py = e.clientY; });
    this.scrollEl.addEventListener("pointerup", function (e) {
      if (px === null || !self.ready || self.flipping) { px = null; return; }
      var dx = e.clientX - px, dy = e.clientY - py; px = null;
      if (self.zoom === 1 && Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.4) {
        self.go(dx < 0 ? 1 : -1); return;
      }
      if (Math.abs(dx) < 6 && Math.abs(dy) < 6 && e.target.closest(".fb-book")) {
        var r = self.bookEl.getBoundingClientRect();
        var rel = (e.clientX - r.left) / r.width;
        if (rel < 0.16) self.go(-1);
        else if (rel > 0.84) self.go(1);
      }
    });
    this.setStatus("idle");
  };

  Flipbook.prototype.setStatus = function (state, pct) {
    if (state === "ready") { this.statusEl.hidden = true; return; }
    this.statusEl.hidden = false;
    var spinner = this.statusEl.querySelector(".fb-spinner");
    if (state === "loading") {
      if (!spinner) {
        spinner = el('<div class="fb-spinner" aria-hidden="true"></div>');
        this.statusEl.querySelector(".fb-status-card").prepend(spinner);
      }
      spinner.hidden = false;
      this.statusTitle.textContent = this.title;
      this.statusText.textContent = pct != null
        ? "Φορτώνεται… " + pct + "%" : "Φορτώνεται…";
      this.progressEl.hidden = pct == null;
      if (pct != null) this.progressBar.style.width = pct + "%";
      this.statusBtn.hidden = true;
    } else if (state === "error") {
      if (spinner) spinner.hidden = true;
      this.progressEl.hidden = true;
      this.statusTitle.textContent = "Δεν φορτώθηκε το έντυπο";
      this.statusText.textContent =
        "Κάτι πήγε στραβά με τη φόρτωση. Δοκιμάστε ξανά ή κατεβάστε το PDF.";
      this.statusBtn.hidden = false;
      this.statusBtn.textContent = "Δοκιμάστε ξανά";
    } else {
      if (spinner) spinner.hidden = true;
      this.progressEl.hidden = true;
      this.statusTitle.textContent = this.title;
      this.statusText.textContent = "Ξεφυλλίστε το εδώ, μέσα στο site.";
      this.statusBtn.hidden = false;
      this.statusBtn.textContent = "Ξεφυλλίστε";
    }
  };

  Flipbook.prototype.load = function (force) {
    if (!this.url) return;
    if (this.started && !force) return;
    this.started = true; this.ready = false;
    var gen = ++this.generation, self = this;
    this.setStatus("loading");
    this.updateControls();
    loadPdfJs().then(function (pdfjsLib) {
      if (gen !== self.generation) return null;
      var task = pdfjsLib.getDocument({
        url: self.url,
        cMapUrl: PDFJS_BASE + "cmaps/",
        cMapPacked: true,
        standardFontDataUrl: PDFJS_BASE + "standard_fonts/"
      });
      self.task = task;
      task.onProgress = function (p) {
        if (gen !== self.generation || !p.total) return;
        self.setStatus("loading", Math.min(99, Math.round(p.loaded / p.total * 100)));
      };
      return task.promise;
    }).then(function (pdf) {
      if (!pdf || gen !== self.generation) return;
      self.pdf = pdf; self.numPages = pdf.numPages;
      return pdf.getPage(1).then(function (page) {
        if (gen !== self.generation) return;
        var vp = page.getViewport({ scale: 1 });
        self.pagePtW = vp.width; self.aspect = vp.width / vp.height;
        self.buildViews(1);
        self.layout();
        return self.renderView(self.views[self.viewIdx]);
      }).then(function () {
        if (gen !== self.generation) return;
        self.ready = true;
        self.setStatus("ready");
        self.updateControls();
        self.prefetch();
      });
    }).catch(function () {
      if (gen !== self.generation) return;
      self.started = false;
      self.setStatus("error");
      self.updateControls();
    });
  };

  /* Αλλαγή εντύπου στον ίδιο reader (αρχείο) */
  Flipbook.prototype.setDocument = function (url, filename, title) {
    if (this.url === url && (this.ready || this.started)) return;
    this.generation++;
    if (this.task) { try { this.task.destroy(); } catch (e) {} this.task = null; }
    this.pdf = null; this.numPages = 0; this.cache.clear(); this.pending.clear();
    this.url = url; this.filename = filename; this.title = title;
    this.zoom = 1; this.viewIdx = 0; this.started = false; this.ready = false;
    this.scrollEl.setAttribute("aria-label",
      title + " — ξεφυλλίστε με τα βέλη, σύρσιμο ή τα κουμπιά");
    this.paintPage(this.leftEl, null); this.paintPage(this.rightEl, null);
    this.layout();
    this.load();
  };

  Flipbook.prototype.buildViews = function (anchor) {
    var views = [], n = this.numPages;
    if (this.single || n < 2) {
      for (var i = 1; i <= n; i++) views.push({ left: null, right: i });
    } else {
      views.push({ left: null, right: 1 });
      for (var j = 2; j <= n; j += 2) {
        views.push({ left: j, right: j + 1 <= n ? j + 1 : null });
      }
    }
    this.views = views;
    this.viewIdx = 0;
    for (var k = 0; k < views.length; k++) {
      if (views[k].left === anchor || views[k].right === anchor) { this.viewIdx = k; break; }
    }
  };

  Flipbook.prototype.anchorPage = function () {
    var v = this.views[this.viewIdx];
    if (!v) return 1;
    return v.left || v.right || 1;
  };

  Flipbook.prototype.layout = function () {
    var stageW = this.scrollEl.clientWidth || this.root.clientWidth || 800;
    var padX = 72, padY = 80;
    var availW = Math.max(260, stageW - padX);
    var landscape = this.aspect > 1.15;
    var single = landscape || stageW < 860;
    var modeChanged = single !== this.single;
    this.single = single;
    var across = single ? 1 : 2;
    var maxH = Math.max(320, Math.min(window.innerHeight * 0.8, 880) - padY);
    var bookW = availW, bookH = (bookW / across) / this.aspect;
    if (bookH > maxH) { bookH = maxH; bookW = bookH * this.aspect * across; }
    this.bookW = bookW * this.zoom; this.bookH = bookH * this.zoom;
    this.bookEl.style.width = this.bookW + "px";
    this.bookEl.style.height = this.bookH + "px";
    this.bookEl.classList.toggle("is-single", single);
    return modeChanged;
  };

  Flipbook.prototype.onResize = function () {
    var anchor = this.anchorPage();
    var modeChanged = this.layout();
    if (!this.ready) return;
    if (modeChanged) this.buildViews(anchor);
    this.renderView(this.views[this.viewIdx]);
    this.updateControls();
  };

  Flipbook.prototype.renderScale = function () {
    var across = this.single ? 1 : 2;
    var pageDisplayW = (this.bookW || 600) / across;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var scale = pageDisplayW / this.pagePtW * dpr;
    var maxPx = 2300;
    if (this.pagePtW * scale > maxPx) scale = maxPx / this.pagePtW;
    return Math.max(0.35, Math.round(scale * 4) / 4);
  };

  Flipbook.prototype.renderPage = function (n) {
    if (!n || !this.pdf) return Promise.resolve(null);
    var scale = this.renderScale();
    var key = n + "@" + scale;
    if (this.cache.has(key)) return Promise.resolve(this.cache.get(key));
    if (this.pending.has(key)) return this.pending.get(key);
    var self = this, gen = this.generation;
    var promise = this.pdf.getPage(n).then(function (page) {
      var vp = page.getViewport({ scale: scale });
      var canvas = document.createElement("canvas");
      canvas.width = Math.floor(vp.width); canvas.height = Math.floor(vp.height);
      var ctx = canvas.getContext("2d");
      ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, canvas.width, canvas.height);
      return page.render({ canvasContext: ctx, viewport: vp }).promise.then(function () {
        if (gen === self.generation) {
          self.cache.set(key, canvas);
          if (self.cache.size > 18) {
            var first = self.cache.keys().next().value;
            if (first !== key) self.cache.delete(first);
          }
        }
        self.pending.delete(key);
        return canvas;
      });
    }).catch(function () { self.pending.delete(key); return null; });
    this.pending.set(key, promise);
    return promise;
  };

  Flipbook.prototype.paintPage = function (pageEl, canvas) {
    var target = pageEl.querySelector("canvas");
    pageEl.classList.toggle("is-empty", !canvas);
    if (!canvas) { target.width = 0; target.height = 0; return; }
    target.width = canvas.width; target.height = canvas.height;
    target.getContext("2d").drawImage(canvas, 0, 0);
  };

  Flipbook.prototype.renderView = function (view) {
    var self = this;
    if (!view) return Promise.resolve();
    return Promise.all([
      this.renderPage(view.left), this.renderPage(view.right)
    ]).then(function (canvases) {
      self.paintPage(self.leftEl, canvases[0]);
      self.paintPage(self.rightEl, canvases[1]);
    });
  };

  Flipbook.prototype.prefetch = function () {
    var self = this;
    var run = function () {
      [self.viewIdx + 1, self.viewIdx - 1].forEach(function (i) {
        var v = self.views[i];
        if (v) { self.renderPage(v.left); self.renderPage(v.right); }
      });
    };
    if ("requestIdleCallback" in window) requestIdleCallback(run, { timeout: 1500 });
    else setTimeout(run, 350);
  };

  Flipbook.prototype.updateControls = function () {
    var ready = this.ready, v = this.views[this.viewIdx];
    var atStart = this.viewIdx <= 0, atEnd = this.viewIdx >= this.views.length - 1;
    this.prevBtns.forEach(function (b) { b.disabled = !ready || atStart || this.flipping; }, this);
    this.nextBtns.forEach(function (b) { b.disabled = !ready || atEnd || this.flipping; }, this);
    this.zoomOut.disabled = !ready || this.zoom <= 1;
    this.zoomIn.disabled = !ready || this.zoom >= 3;
    this.zoomLabel.textContent = Math.round(this.zoom * 100) + "%";
    this.slider.disabled = !ready;
    if (ready && v) {
      this.slider.max = this.numPages;
      this.slider.value = this.anchorPage();
      this.output.textContent = (v.left && v.right)
        ? "Σελίδες " + v.left + "–" + v.right + " / " + this.numPages
        : "Σελίδα " + (v.left || v.right) + " / " + this.numPages;
    } else {
      this.output.textContent = this.numPages ? "— / " + this.numPages : "—";
    }
  };

  Flipbook.prototype.go = function (dir) {
    if (!this.ready || this.flipping) return;
    var target = this.viewIdx + dir;
    if (target < 0 || target >= this.views.length) return;
    this.flipTo(target, dir);
  };

  Flipbook.prototype.jumpTo = function (page) {
    if (!this.ready || this.flipping || !page) return;
    page = Math.max(1, Math.min(this.numPages, page));
    var idx = this.viewIdx;
    for (var i = 0; i < this.views.length; i++) {
      if (this.views[i].left === page || this.views[i].right === page) { idx = i; break; }
    }
    if (idx === this.viewIdx) { this.updateControls(); return; }
    if (Math.abs(idx - this.viewIdx) === 1) { this.flipTo(idx, idx > this.viewIdx ? 1 : -1); return; }
    var self = this;
    this.viewIdx = idx;
    this.bookEl.style.transition = "opacity .25s";
    this.bookEl.style.opacity = "0.25";
    this.renderView(this.views[idx]).then(function () {
      self.bookEl.style.opacity = "1";
      self.updateControls(); self.prefetch();
    });
    this.updateControls();
  };

  Flipbook.prototype.flipTo = function (targetIdx, dir) {
    var self = this;
    var cur = this.views[this.viewIdx], nxt = this.views[targetIdx];
    if (reduced || !this.leafEl.animate) {
      this.viewIdx = targetIdx;
      this.renderView(nxt).then(function () { self.updateControls(); self.prefetch(); });
      this.updateControls();
      return;
    }
    this.flipping = true;
    this.updateControls();
    /* Σελίδες που χρειάζονται: βάση + δύο όψεις φύλλου */
    var need = this.single
      ? [cur.right, nxt.right]
      : [cur.left, cur.right, nxt.left, nxt.right];
    Promise.all(need.map(function (n) { return self.renderPage(n); }))
      .then(function () {
        return Promise.all([
          self.renderPage(cur.left), self.renderPage(cur.right),
          self.renderPage(nxt.left), self.renderPage(nxt.right)
        ]);
      })
      .then(function (c) {
        var curL = c[0], curR = c[1], nxtL = c[2], nxtR = c[3];
        /* Μία όψη φύλλου, εναλλαγή περιεχομένου στις 90° με
           καθρεφτισμένο canvas — αξιόπιστο σε όλους τους browsers,
           χωρίς εξάρτηση από backface-visibility. */
        var firstFace, secondFace, from, to, fadeLeaf = false;
        if (self.single) {
          if (dir > 0) {
            self.paintPage(self.rightEl, nxtR);
            firstFace = curR; secondFace = null;
            from = 0; to = -180; fadeLeaf = true;
          } else {
            self.paintPage(self.rightEl, curR);
            firstFace = null; secondFace = nxtR;
            from = -180; to = 0; fadeLeaf = true;
          }
        } else if (dir > 0) {
          self.paintPage(self.leftEl, curL);
          self.paintPage(self.rightEl, nxtR);
          firstFace = curR; secondFace = nxtL;
          from = 0; to = -180;
        } else {
          self.paintPage(self.leftEl, nxtL);
          self.paintPage(self.rightEl, curR);
          firstFace = curL; secondFace = nxtR;
          from = -180; to = 0;
        }
        var mid = (from + to) / 2;
        var mirroredFirst = from === -180;
        self.paintFace(self.frontEl, firstFace, !firstFace, mirroredFirst);
        self.leafEl.classList.add("is-on");
        var half = 380;
        var shade = self.frontEl.querySelector(".fb-shade");
        var shadeAnim = shade ? shade.animate(
          [{ opacity: 0 }, { opacity: 0.85, offset: 0.5 }, { opacity: 0 }],
          { duration: half * 2, easing: "ease-in-out", fill: "forwards" }) : null;
        var anim1 = self.leafEl.animate([
          { transform: "rotateY(" + from + "deg)", opacity: fadeLeaf && dir < 0 ? 0 : 1 },
          { transform: "rotateY(" + mid + "deg)", opacity: 1 }
        ], { duration: half, easing: "cubic-bezier(.45,.05,.65,.4)", fill: "forwards" });
        var anim2 = null;
        var done = function () {
          self.viewIdx = targetIdx;
          self.leafEl.classList.remove("is-on");
          if (anim1) anim1.cancel();
          if (anim2) anim2.cancel();
          if (shadeAnim) shadeAnim.cancel();
          self.flipping = false;
          self.renderView(nxt).then(function () {
            self.updateControls(); self.prefetch();
          });
          self.updateControls();
        };
        var phase2 = function () {
          self.paintFace(self.frontEl, secondFace, !secondFace, !mirroredFirst);
          anim2 = self.leafEl.animate([
            { transform: "rotateY(" + mid + "deg)", opacity: 1 },
            { transform: "rotateY(" + to + "deg)", opacity: fadeLeaf && dir > 0 ? 0 : 1 }
          ], { duration: half, easing: "cubic-bezier(.3,.6,.35,1)", fill: "forwards" });
          if (anim2.finished) anim2.finished.then(done).catch(done);
          else setTimeout(done, half + 30);
        };
        if (anim1.finished) anim1.finished.then(phase2).catch(phase2);
        else setTimeout(phase2, half + 10);
      })
      .catch(function () {
        self.flipping = false;
        self.viewIdx = targetIdx;
        self.renderView(nxt);
        self.updateControls();
      });
  };

  Flipbook.prototype.paintFace = function (faceEl, canvas, blank, mirrored) {
    faceEl.classList.toggle("is-blank", !!blank || !canvas);
    var target = faceEl.querySelector("canvas");
    target.classList.toggle("is-mirrored", !!mirrored);
    target.style.display = canvas ? "block" : "none";
    if (canvas) {
      target.width = canvas.width; target.height = canvas.height;
      target.getContext("2d").drawImage(canvas, 0, 0);
    }
  };

  Flipbook.prototype.setZoom = function (dir) {
    if (!this.ready) return;
    var levels = [1, 1.25, 1.5, 1.75, 2, 2.5, 3];
    var i = levels.indexOf(this.zoom);
    i = Math.max(0, Math.min(levels.length - 1, i + dir));
    if (levels[i] === this.zoom) return;
    this.zoom = levels[i];
    var anchor = this.anchorPage();
    var modeChanged = this.layout();
    if (modeChanged) this.buildViews(anchor);
    var self = this;
    this.renderView(this.views[this.viewIdx]).then(function () {
      if (self.zoom > 1) {
        self.scrollEl.scrollLeft = (self.scrollEl.scrollWidth - self.scrollEl.clientWidth) / 2;
      } else {
        self.scrollEl.scrollLeft = 0; self.scrollEl.scrollTop = 0;
      }
      self.updateControls();
    });
    this.updateControls();
  };

  var books = [];
  document.querySelectorAll("[data-flipbook]").forEach(function (root) {
    books.push(new Flipbook(root));
  });

})();
