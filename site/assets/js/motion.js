
/* Κίνηση Shyen: λέξη-λέξη blur reveal, staggered scroll reveal,
   ελαφρύ parallax, carousel. Αργή και «αναπνευστική». */
(function(){
  "use strict";
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* --- Σπάσιμο τίτλων σε λέξεις (κρατάει <em> και <br>) --- */
  function splitWords(el){
    var i = 0;
    function walk(node){
      Array.prototype.slice.call(node.childNodes).forEach(function(child){
        if(child.nodeType === 3){
          var frag = document.createDocumentFragment();
          child.textContent.split(/(\s+)/).forEach(function(part){
            if(!part) return;
            if(/^\s+$/.test(part)){ frag.appendChild(document.createTextNode(" ")); return; }
            var sp = document.createElement("span");
            sp.className = "w"; sp.textContent = part;
            sp.style.setProperty("--i", i++);
            frag.appendChild(sp);
          });
          node.replaceChild(frag, child);
        } else if(child.nodeType === 1 && child.tagName !== "BR"){
          walk(child);
        }
      });
    }
    walk(el);
  }
  document.querySelectorAll(".section-head h2, .page-hero h1").forEach(function(h){
    h.classList.add("split-words");
  });
  document.querySelectorAll(".split-words").forEach(splitWords);

  /* --- Αυτόματο staggered reveal σε κάρτες/λίστες --- */
  var autoSel = ".card, .news-item, .archive-item, .gallery-item, .section-head, .stats, .split, .video-embed, .pdf-reader, .notice";
  document.querySelectorAll(autoSel).forEach(function(el){
    if(el.hasAttribute("data-reveal") || el.closest(".terra-hero")) return;
    el.setAttribute("data-reveal", "");
    var sibs = el.parentElement ? Array.prototype.indexOf.call(el.parentElement.children, el) : 0;
    el.style.setProperty("--d", ((sibs % 4) * 110) + "ms");
  });

  var revealEls = document.querySelectorAll("[data-reveal], .split-words");
  if(reduced || !("IntersectionObserver" in window)){
    revealEls.forEach(function(el){ el.classList.add("in"); });
  } else {
    var io = new IntersectionObserver(function(entries){
      entries.forEach(function(en){
        if(en.isIntersecting){ en.target.classList.add("in"); io.unobserve(en.target); }
      });
    }, { threshold: 0.01, rootMargin: "0px 0px 160% 0px" });
    revealEls.forEach(function(el){ io.observe(el); });
    /* Fallback: ό,τι έχει μπει (ή περάσει) το viewport αποκαλύπτεται
       πάντα — κανένα περιεχόμενο δεν μένει μόνιμα κρυμμένο. */
    function revealCheck(){
      var vh = window.innerHeight;
      revealEls.forEach(function(el){
        if(el.classList.contains("in")) return;
        var r = el.getBoundingClientRect();
        if(r.height && r.top < vh * 2.6 && r.bottom > -vh){
          el.classList.add("in"); io.unobserve(el);
        }
      });
    }
    window.addEventListener("scroll", revealCheck, { passive: true });
    window.addEventListener("resize", revealCheck, { passive: true });
    window.addEventListener("hashchange", function(){ setTimeout(revealCheck, 80); });
    revealCheck();
    var tries = 0, iv = setInterval(function(){
      revealCheck();
      if(++tries > 14) clearInterval(iv);
    }, 450);
    /* Hero τίτλος: ξεκινά αμέσως με το φόρτωμα */
    requestAnimationFrame(function(){
      setTimeout(function(){
        document.querySelectorAll(".terra-hero .split-words, .terra-hero [data-reveal]").forEach(function(el){
          el.classList.add("in");
        });
      }, 120);
    });
  }

  /* --- Parallax (rAF, μόνο ορατά στοιχεία) --- */
  var px = Array.prototype.slice.call(document.querySelectorAll("[data-parallax]"));
  document.querySelectorAll(".page-hero .hero-media").forEach(function(el){
    el.setAttribute("data-parallax", "0.08"); px.push(el);
  });
  if(!reduced && px.length){
    var ticking = false;
    function update(){
      ticking = false;
      var vh = window.innerHeight;
      px.forEach(function(el){
        var r = el.getBoundingClientRect();
        if(r.bottom < 0 || r.top > vh) return;
        var speed = parseFloat(el.getAttribute("data-parallax")) || 0.1;
        var offset = (r.top + r.height / 2 - vh / 2) * -speed;
        el.style.transform = "translate3d(0," + offset.toFixed(1) + "px,0)";
      });
    }
    function onScroll(){ if(!ticking){ ticking = true; requestAnimationFrame(update); } }
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    window.addEventListener("hashchange", function(){ setTimeout(onScroll, 60); });
    update();
  }

  /* --- Hero βίντεο: παύση/αναπαραγωγή, σεβασμός σε reduced motion
         και εξοικονόμηση δεδομένων, παύση εκτός οθόνης --- */
  var vid = document.querySelector(".hero-video");
  var vbtn = document.getElementById("hero-pause");
  if (vid && vbtn) {
    var userPaused = false;
    var saveData = navigator.connection && navigator.connection.saveData;
    var syncVideo = function () {
      var p = vid.paused;
      vbtn.querySelector("span").textContent = p ? "▶" : "❚❚";
      vbtn.setAttribute("aria-label", p ? "Αναπαραγωγή βίντεο" : "Παύση βίντεο");
    };
    vbtn.addEventListener("click", function () {
      if (vid.paused) { userPaused = false; var pr = vid.play(); if (pr) pr.catch(function(){}); }
      else { userPaused = true; vid.pause(); }
      syncVideo();
    });
    vid.addEventListener("play", syncVideo);
    vid.addEventListener("pause", syncVideo);
    if (reduced || saveData) {
      vid.removeAttribute("autoplay");
      vid.pause();
    } else if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) {
            if (!userPaused) { var pr = vid.play(); if (pr) pr.catch(function(){}); }
          } else { vid.pause(); }
        });
      }, { threshold: 0.12 }).observe(vid);
    }
    syncVideo();
  }

  /* --- Λωρίδα φωτογραφιών: κουμπί παύσης --- */
  var strip = document.querySelector(".strip");
  var sbtn = document.getElementById("strip-pause");
  if (strip && sbtn) {
    var syncStrip = function () {
      var p = strip.classList.contains("is-paused");
      sbtn.querySelector("span").textContent = p ? "▶" : "❚❚";
      sbtn.setAttribute("aria-pressed", String(p));
      sbtn.setAttribute("aria-label", p ? "Συνέχιση κίνησης φωτογραφιών" : "Παύση κίνησης φωτογραφιών");
    };
    if (reduced) strip.classList.add("is-paused");
    sbtn.addEventListener("click", function () {
      strip.classList.toggle("is-paused");
      syncStrip();
    });
    syncStrip();
  }
})();
