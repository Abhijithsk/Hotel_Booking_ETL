/* Predict page: live updates, sliders, an animated gauge and a short history. */
(function () {
  var form = document.getElementById("bookingForm");
  if (!form) return;
  var defaults = JSON.parse(document.getElementById("page-data").textContent).defaults;
  var gauge = new Gauge(document.getElementById("resultGauge"));
  var live = document.getElementById("liveToggle"), button = document.getElementById("predictBtn");
  var history = [], last = null, timer = null, token = 0;

  var EXAMPLES = {
    low: { hotel: "resort hotel", lead_time: 7, weekend_nights: 1, week_nights: 2, adults: 2, children: 0, babies: 0,
      country: "PRT", customer_type: "transient", is_repeat_guest: true, market_segment: "direct",
      distribution_channel: "direct", deposit_type: "no deposit", meal: "bb", reserved_room_type: "a",
      avg_daily_rate: 70, special_requests: 2, booking_changes: 1, waiting_days: 0, has_agent: false,
      has_company: false, previous_cancellations: 0, previous_bookings_kept: 3 },
    high: { hotel: "city hotel", lead_time: 240, weekend_nights: 2, week_nights: 3, adults: 2, children: 0, babies: 0,
      country: "PRT", customer_type: "transient", is_repeat_guest: false, market_segment: "online ta",
      distribution_channel: "ta/to", deposit_type: "no deposit", meal: "bb", reserved_room_type: "a",
      avg_daily_rate: 125, special_requests: 0, booking_changes: 0, waiting_days: 0, has_agent: true,
      has_company: false, previous_cancellations: 0, previous_bookings_kept: 0 }
  };

  function el(id) { return document.getElementById(id); }

  /* ------------------------------------------------------------ form helpers */
  function fill(values) {
    Object.keys(values).forEach(function (k) {
      var input = el(k); if (!input) return;
      if (input.type === "checkbox") input.checked = !!Number(values[k]) || values[k] === true;
      else input.value = values[k];
      input.dispatchEvent(new Event("sync"));
    });
  }
  function collect() {
    var data = {};
    Array.prototype.forEach.call(form.elements, function (f) {
      if (!f.name || f.type === "range") return;
      data[f.name] = f.type === "checkbox" ? (f.checked ? "1" : "0") : f.value;
    });
    return data;
  }
  function clearErrors() {
    form.querySelectorAll(".is-invalid").forEach(function (f) { f.classList.remove("is-invalid"); });
    form.querySelectorAll("[data-error-for]").forEach(function (m) { m.textContent = ""; });
  }
  function showErrors(errors) {
    var first = null;
    Object.keys(errors).forEach(function (name) {
      var input = el(name), msg = form.querySelector('[data-error-for="' + name + '"]');
      if (input) { input.classList.add("is-invalid"); first = first || input; }
      if (msg) msg.textContent = errors[name];
    });
    if (first && !live.checked) first.focus();
  }

  /* a slider that stays in step with its number box */
  form.querySelectorAll("input[data-slider]").forEach(function (number) {
    var range = document.createElement("input");
    range.type = "range"; range.min = number.min; range.max = Math.min(number.max, 400);
    range.step = number.step; range.value = number.value;
    range.setAttribute("aria-label", number.labels[0].textContent + " slider");
    number.parentNode.insertBefore(range, number.nextSibling);
    range.addEventListener("input", function () { number.value = range.value; number.dispatchEvent(new Event("input", { bubbles: true })); });
    number.addEventListener("sync", function () { range.value = number.value; });
    number.addEventListener("input", function () { range.value = number.value; });
  });

  /* --------------------------------------------------------------- results */
  function sign(n) { return (n > 0 ? "+" : n < 0 ? "−" : "±") + Math.abs(n).toFixed(1); }

  function render(r) {
    last = r;
    el("resultEmpty").classList.add("d-none"); el("resultBody").classList.remove("d-none");
    gauge.set(r.percent, r.baseline_percent, r.risk);
    var verdict = el("resultVerdict");
    verdict.textContent = PredictApi.verdict(r.risk);
    verdict.className = "ticket-verdict verdict-" + r.risk.toLowerCase();
    var diff = r.percent - r.baseline_percent;
    el("resultCompare").textContent = "The tick on the gauge is the average of " + r.baseline_percent.toFixed(1) +
      "%. This booking is " + (Math.abs(diff) < 1 ? "about average." :
      Math.abs(diff).toFixed(1) + " points " + (diff > 0 ? "above" : "below") + " it.");
    var s = r.segment;
    el("segIcon").className = "bi fs-4 " + s.icon;
    el("segName").textContent = s.name; el("segText").textContent = s.text;
    el("segStats").textContent = s.share + "% of all bookings, " + s.cancel_rate + "% of this segment cancel";

    var list = el("whatIfList"); list.textContent = "";
    r.what_if.forEach(function (w) {
      var li = document.createElement("li");
      var label = document.createElement("span"); label.textContent = w.label;
      var delta = document.createElement("span");
      delta.className = "delta " + (w.change < 0 ? "delta-down" : w.change > 0 ? "delta-up" : "");
      delta.textContent = w.percent.toFixed(1) + "% (" + sign(w.change) + ")";
      var bar = document.createElement("div"); bar.className = "delta-bar";
      var fillBar = document.createElement("span"); fillBar.style.width = Math.min(Math.abs(w.change) * 2, 100) + "%";
      bar.appendChild(fillBar);
      li.appendChild(label); li.appendChild(delta); li.appendChild(bar); list.appendChild(li);
    });
    el("whatIfBox").classList.toggle("d-none", r.what_if.length === 0);
  }

  function remember(r, values) {
    var previous = history.length ? history[0].percent : null;
    var same = history.length && history[0].key === JSON.stringify(values);
    if (same) return;
    history.unshift({ percent: r.percent, risk: r.risk, key: JSON.stringify(values),
      note: values.lead_time + " days ahead, €" + Number(values.avg_daily_rate).toFixed(0),
      change: previous === null ? null : r.percent - previous });
    history = history.slice(0, 6);
    var list = el("historyList"); list.textContent = "";
    history.forEach(function (h) {
      var li = document.createElement("li");
      var left = document.createElement("span"); left.textContent = h.note;
      var right = document.createElement("span"); right.className = "pill";
      right.textContent = h.percent.toFixed(1) + "%" + (h.change === null ? "" : " (" + sign(h.change) + ")");
      li.appendChild(left); li.appendChild(right); list.appendChild(li);
    });
    el("historyPanel").classList.remove("d-none");
  }

  function message(text) {
    el("resultBody").classList.add("d-none");
    var empty = el("resultEmpty"); empty.classList.remove("d-none"); empty.textContent = "";
    var p = document.createElement("p"); p.className = "mb-0 mx-auto"; p.style.color = "var(--red)"; p.textContent = text;
    empty.appendChild(p);
  }

  function predict() {
    var mine = ++token, values = collect();
    clearErrors(); button.disabled = true;
    PredictApi.send(values).then(function (body) {
      if (mine !== token) return;
      button.disabled = false;
      if (body.ok) { render(body.result); remember(body.result, values); return; }
      if (body.errors && Object.keys(body.errors).length) showErrors(body.errors);
      else message(body.message || "The prediction failed.");
    });
  }
  function schedule() { if (live.checked) { clearTimeout(timer); timer = setTimeout(predict, 350); } }

  form.addEventListener("submit", function (e) { e.preventDefault(); predict(); });
  form.addEventListener("input", schedule);
  form.addEventListener("change", schedule);

  document.querySelectorAll("[data-example]").forEach(function (b) {
    b.addEventListener("click", function () { fill(EXAMPLES[b.dataset.example]); clearTimeout(timer); predict(); });
  });
  el("resetBtn").addEventListener("click", function () {
    fill(defaults); el("arrival_date").value = PredictApi.arrival(30); clearErrors(); clearTimeout(timer); predict(); });
  el("copyBtn").addEventListener("click", function () {
    if (!last) return;
    var text = "Cancellation risk " + last.percent.toFixed(1) + "% (" + last.risk.toLowerCase() + "), guest segment: " + last.segment.name + ".";
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(function () { Toast.show("Result copied"); },
      function () { Toast.show("Copy is not allowed in this browser"); });
  });

  el("arrival_date").value = PredictApi.arrival(30);
  form.querySelectorAll("input[data-slider]").forEach(function (n) { n.dispatchEvent(new Event("sync")); });
  if (!form.querySelector("input:disabled")) predict();
})();
