(function () {
  var data = JSON.parse(document.getElementById("page-data").textContent);
  var rows = data.monthly, metric = "count", year = "all", chart;

  function build() {
    var use = rows.filter(function (r) { return year === "all" || r.arrival_year_month.indexOf(year) === 0; });
    var labels = use.map(function (r) { return r.arrival_year_month; });
    var series = metric === "count"
      ? [{ label: "All bookings", data: use.map(function (r) { return r.total_bookings; }) },
         { label: "Cancelled", data: use.map(function (r) { return r.cancelled_bookings; }), color: SiteCharts.colors[1] }]
      : [{ label: "Cancellation rate (%)", data: use.map(function (r) { return r.cancellation_rate_pct; }), color: SiteCharts.colors[1] }];
    if (chart) chart.destroy();
    chart = SiteCharts.line("monthChart", labels, series, {
      scales: { y: { beginAtZero: true, title: { display: true, text: metric === "count" ? "Bookings" : "Percent cancelled" } },
        x: { grid: { display: false }, ticks: { maxTicksLimit: 10 } } } });
  }
  Seg.on(document.getElementById("monthMetric"), function (v) { metric = v; build(); });
  Seg.on(document.getElementById("monthYear"), function (v) { year = v; build(); });
  build();

  /* hero ticket: live prediction */
  var ticket = document.getElementById("heroTicket");
  if (!ticket || ticket.dataset.ready !== "1") return;
  var gauge = new Gauge(document.getElementById("heroGauge")), hotel = "city hotel", req = 1, timer;
  var lead = document.getElementById("heroLead"), market = document.getElementById("heroMarket");
  function run() {
    var v = Object.assign({}, data.defaults, { hotel: hotel, lead_time: lead.value, special_requests: req,
      market_segment: market.value, arrival_date: PredictApi.arrival(30) });
    var direct = market.value === "direct" || market.value === "corporate";
    v.distribution_channel = direct ? market.value : "ta/to"; v.has_agent = direct ? 0 : 1;
    PredictApi.send(v).then(function (b) {
      if (!b.ok) return;
      var r = b.result; gauge.set(r.percent, r.baseline_percent, r.risk);
      var el = document.getElementById("heroVerdict"); el.textContent = PredictApi.verdict(r.risk);
      el.className = "ticket-verdict verdict-" + r.risk.toLowerCase();
      document.getElementById("heroSegment").textContent = "Guest segment: " + r.segment.name;
    });
  }
  function later() { clearTimeout(timer); timer = setTimeout(run, 250); }
  Seg.on(document.getElementById("heroHotel"), function (v) { hotel = v; later(); });
  Seg.on(document.getElementById("heroReq"), function (v) { req = +v; later(); });
  lead.addEventListener("input", function () { document.getElementById("heroLeadOut").textContent = lead.value + " days"; later(); });
  market.addEventListener("change", later);
  run();
})();
