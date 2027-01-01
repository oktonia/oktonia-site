
/* Οκτωνιά Ευβοίας — main.js · vanilla, χωρίς εξαρτήσεις */
(function () {
  "use strict";
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* --- Έτος στο footer: <span data-year></span> --- */
  document.querySelectorAll("[data-year]").forEach(function (el) {
    el.textContent = new Date().getFullYear();
  });

  /* --- Header: σκιά/φόντο μετά από scroll --- */
  var header = document.querySelector(".site-header");
  if (header) {
    var onScroll = function () {
      header.classList.toggle("is-scrolled", window.scrollY > 24);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  /* --- Mobile menu --- */
  var toggle = document.querySelector(".nav-toggle");
  var mobileNav = document.querySelector(".mobile-nav");
  if (toggle && mobileNav) {
    var setMenu = function (open) {
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Κλείσιμο μενού" : "Άνοιγμα μενού");
      mobileNav.classList.toggle("is-open", open);
      mobileNav.setAttribute("aria-hidden", String(!open));
      document.body.classList.toggle("nav-open", open);
      if (open) {
        var first = mobileNav.querySelector("a");
        if (first) first.focus();
      } else {
        toggle.focus();
      }
    };
    toggle.addEventListener("click", function () {
      setMenu(toggle.getAttribute("aria-expanded") !== "true");
    });
    mobileNav.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", function () { setMenu(false); });
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && mobileNav.classList.contains("is-open")) setMenu(false);
    });
  }

  /* --- Smooth anchor με offset για το σταθερό header --- */
  document.querySelectorAll('a[href^="#"]').forEach(function (a) {
    a.addEventListener("click", function (e) {
      var id = a.getAttribute("href");
      if (id.length < 2 || id.charAt(1) === "/") return;
      var target = document.querySelector(id);
      if (!target) return;
      e.preventDefault();
      var y = target.getBoundingClientRect().top + window.scrollY - 76;
      window.scrollTo({ top: y, behavior: reduced ? "auto" : "smooth" });
      target.setAttribute("tabindex", "-1");
      target.focus({ preventScroll: true });
      history.pushState(null, "", id);
    });
  });

  /* --- Reveal on scroll (προαιρετικό: class="reveal") --- */
  var revealEls = document.querySelectorAll(".reveal");
  if (revealEls.length && "IntersectionObserver" in window && !reduced) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("is-visible"); io.unobserve(en.target); }
      });
    }, { threshold: 0.12 });
    revealEls.forEach(function (el) { io.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add("is-visible"); });
  }

  /* --- Lightbox για gallery ---
     Markup: <button class="gallery-item" data-lightbox data-full="μεγάλη.jpg" data-caption="Λεζάντα">
               <img src="μικρή.jpg" alt="..."></button>
     Το lightbox element δημιουργείται αυτόματα· δεν χρειάζεται markup στη σελίδα. */
  var items = Array.prototype.slice.call(document.querySelectorAll("[data-lightbox]"));
  if (!items.length) return;

  var lb = document.createElement("div");
  lb.className = "lightbox";
  lb.setAttribute("role", "dialog");
  lb.setAttribute("aria-modal", "true");
  lb.setAttribute("aria-label", "Προβολή φωτογραφίας");
  lb.innerHTML =
    '<button class="lb-btn lb-close" type="button" aria-label="Κλείσιμο">&times;</button>' +
    '<button class="lb-btn lb-prev" type="button" aria-label="Προηγούμενη φωτογραφία">&#8249;</button>' +
    '<img alt="">' +
    '<div class="lightbox-caption"></div>' +
    '<div class="lightbox-count" aria-live="polite"></div>' +
    '<button class="lb-btn lb-next" type="button" aria-label="Επόμενη φωτογραφία">&#8250;</button>';
  document.body.appendChild(lb);

  var lbImg = lb.querySelector("img");
  var lbCap = lb.querySelector(".lightbox-caption");
  var lbCount = lb.querySelector(".lightbox-count");
  var idx = 0, lastFocus = null;

  function show(i) {
    idx = (i + items.length) % items.length;
    var item = items[idx];
    var img = item.querySelector("img");
    lbImg.src = item.getAttribute("data-full") || (img ? img.src : "");
    lbImg.alt = img ? img.alt : "";
    lbCap.textContent = item.getAttribute("data-caption") || (img ? img.alt : "");
    lbCount.textContent = (idx + 1) + " / " + items.length;
    /* Προφόρτωση γειτονικών */
    [idx - 1, idx + 1].forEach(function (n) {
      var it = items[(n + items.length) % items.length];
      var pre = new Image();
      pre.src = it.getAttribute("data-full") || "";
    });
  }
  function open(i) {
    lastFocus = document.activeElement;
    show(i);
    lb.classList.add("is-open");
    document.body.classList.add("lightbox-open");
    lb.querySelector(".lb-close").focus();
  }
  function close() {
    lb.classList.remove("is-open");
    document.body.classList.remove("lightbox-open");
    lbImg.src = "";
    if (lastFocus) lastFocus.focus();
  }

  items.forEach(function (item, i) {
    item.addEventListener("click", function () { open(i); });
  });
  lb.querySelector(".lb-close").addEventListener("click", close);
  lb.querySelector(".lb-prev").addEventListener("click", function () { show(idx - 1); });
  lb.querySelector(".lb-next").addEventListener("click", function () { show(idx + 1); });
  lb.addEventListener("click", function (e) { if (e.target === lb) close(); });
  document.addEventListener("keydown", function (e) {
    if (!lb.classList.contains("is-open")) return;
    if (e.key === "Escape") close();
    if (e.key === "ArrowLeft") show(idx - 1);
    if (e.key === "ArrowRight") show(idx + 1);
  });
  /* Swipe σε κινητό */
  var touchX = null;
  lb.addEventListener("touchstart", function (e) { touchX = e.changedTouches[0].clientX; }, { passive: true });
  lb.addEventListener("touchend", function (e) {
    if (touchX === null) return;
    var dx = e.changedTouches[0].clientX - touchX;
    if (Math.abs(dx) > 48) show(idx + (dx < 0 ? 1 : -1));
    touchX = null;
  }, { passive: true });
})();


