/* Shared behaviour: theme, toast, segmented controls, sortable tables, lightbox, gauge, count-up. */
(function () {
  var root = document.documentElement;
  function savedTheme() { try { return localStorage.getItem("theme"); } catch (e) { return null; } }
  function setTheme(t) {
    root.setAttribute("data-bs-theme", t);
    try { localStorage.setItem("theme", t); } catch (e) { /* storage unavailable */ }
    var b = document.getElementById("themeToggle");
    if (b) b.querySelector("i").className = "bi " + (t === "dark" ? "bi-sun" : "bi-moon-stars");
    if (window.SiteCharts) SiteCharts.refresh();
  }
  var start = savedTheme() || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  root.setAttribute("data-bs-theme", start);
  document.addEventListener("DOMContentLoaded", function () {
    var b = document.getElementById("themeToggle");
    if (b) {
      b.querySelector("i").className = "bi " + (start === "dark" ? "bi-sun" : "bi-moon-stars");
      b.addEventListener("click", function () {
        setTheme(root.getAttribute("data-bs-theme") === "dark" ? "light" : "dark");
      });
    }
    initSort(); initCount(); initLightbox();
  });

  window.Toast = {
    show: function (text) {
      var t = document.getElementById("toast");
      if (!t) return;
      t.textContent = text; t.classList.add("show");
      clearTimeout(t._h); t._h = setTimeout(function () { t.classList.remove("show"); }, 2200);
    }
  };

  /* segmented control: Seg.on(el, fn) calls fn(value); Seg.set(el, value) */
  window.Seg = {
    on: function (el, fn) {
      el.addEventListener("click", function (e) {
        var b = e.target.closest(".seg-btn"); if (!b) return;
        Seg.set(el, b.dataset.value); fn(b.dataset.value);
      });
    },
    set: function (el, value) {
      el.querySelectorAll(".seg-btn").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.dataset.value === String(value)));
      });
    }
  };

  function initSort() {
    document.querySelectorAll("table.table-sort").forEach(function (table) {
      table.querySelectorAll("th[data-sort]").forEach(function (th, i) {
        th.tabIndex = 0;
        function go() {
          var dir = th.classList.contains("asc") ? -1 : 1, body = table.tBodies[0];
          table.querySelectorAll("th").forEach(function (x) { x.classList.remove("asc", "desc"); });
          th.classList.add(dir === 1 ? "asc" : "desc");
          var idx = Array.prototype.indexOf.call(th.parentNode.children, th);
          var rows = Array.prototype.slice.call(body.rows);
          rows.sort(function (a, b) {
            var x = a.cells[idx].dataset.v, y = b.cells[idx].dataset.v;
            var nx = parseFloat(x), ny = parseFloat(y);
            if (!isNaN(nx) && !isNaN(ny)) return (nx - ny) * dir;
            return String(x).localeCompare(String(y)) * dir;
          });
          rows.forEach(function (r) { body.appendChild(r); });
        }
        th.addEventListener("click", go);
        th.addEventListener("keydown", function (e) { if (e.key === "Enter") go(); });
      });
    });
    var f = document.querySelector("[data-filter-table]");
    if (f) f.addEventListener("input", function () {
      var q = f.value.toLowerCase(), n = 0;
      document.querySelectorAll(f.dataset.filterTable + " tbody tr").forEach(function (r) {
        var show = r.textContent.toLowerCase().indexOf(q) > -1; r.hidden = !show; if (show) n++;
      });
      var c = document.querySelector(f.dataset.filterCount); if (c) c.textContent = n;
    });
  }

  function initCount() {
    var els = document.querySelectorAll("[data-count]");
    if (!els.length) return;
    var reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return; io.unobserve(en.target);
        var el = en.target, end = parseFloat(el.dataset.count), d = +(el.dataset.decimals || 0);
        var suffix = el.dataset.suffix || "", t0 = null;
        function fmt(v) { return v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }) + suffix; }
        if (reduce) { el.textContent = fmt(end); return; }
        function tick(t) {
          if (!t0) t0 = t; var p = Math.min((t - t0) / 900, 1);
          el.textContent = fmt(end * (1 - Math.pow(1 - p, 3)));
          if (p < 1) requestAnimationFrame(tick);
        }
        requestAnimationFrame(tick);
      });
    });
    els.forEach(function (e) { io.observe(e); });
  }

  function initLightbox() {
    var modalEl = document.getElementById("imageModal"); if (!modalEl) return;
    var modal = new bootstrap.Modal(modalEl), items = [], at = 0;
    function show(i) {
      at = (i + items.length) % items.length; var it = items[at];
      document.getElementById("modalImage").src = it.dataset.src;
      document.getElementById("modalImage").alt = it.dataset.title;
      document.getElementById("modalTitle").textContent = it.dataset.title;
      document.getElementById("modalCount").textContent = (at + 1) + " of " + items.length;
    }
    function collect() { items = Array.prototype.filter.call(document.querySelectorAll("[data-lightbox]"), function (e) { return !e.closest("[hidden]") && e.offsetParent !== null; }); }
    document.addEventListener("click", function (e) {
      var t = e.target.closest("[data-lightbox]"); if (!t) return;
      collect(); show(items.indexOf(t)); modal.show();
    });
    document.getElementById("modalPrev").addEventListener("click", function () { show(at - 1); });
    document.getElementById("modalNext").addEventListener("click", function () { show(at + 1); });
    modalEl.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") show(at - 1); if (e.key === "ArrowRight") show(at + 1);
    });
  }

  /* Half-circle gauge: set(percent, baselinePercent, level) */
  window.Gauge = function (svg) {
    this.fill = svg.querySelector(".gauge-fill"); this.text = svg.querySelector(".gauge-text");
    this.tick = svg.querySelector(".gauge-tick"); this.svg = svg;
  };
  Gauge.prototype.set = function (percent, baseline, level) {
    this.fill.style.strokeDashoffset = 100 - percent;
    this.text.textContent = percent.toFixed(0) + "%";
    this.svg.parentNode.classList.remove("risk-low", "risk-medium", "risk-high");
    this.svg.parentNode.classList.add("risk-" + level.toLowerCase());
    var a = Math.PI * (1 - baseline / 100), cx = 100, cy = 100;
    this.tick.setAttribute("x1", cx + 70 * Math.cos(a)); this.tick.setAttribute("y1", cy - 70 * Math.sin(a));
    this.tick.setAttribute("x2", cx + 92 * Math.cos(a)); this.tick.setAttribute("y2", cy - 92 * Math.sin(a));
    this.svg.setAttribute("aria-label", "Cancellation risk " + percent.toFixed(1) + " percent, " + level);
  };
})();
