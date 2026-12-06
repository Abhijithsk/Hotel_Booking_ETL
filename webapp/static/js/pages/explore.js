(function () {
  var data = JSON.parse(document.getElementById("page-data").textContent);
  var group = 0, metric = "bookings", chart;
  var names = { bookings: "Bookings", cancel: "Cancellation rate (%)", rate: "Average price per night (€)" };
  function fmt(k, v) { return k === "cancel" ? v + "%" : k === "rate" ? "€" + v : v.toLocaleString("en-US"); }
  function draw() {
    var b = data.breakdowns[group];
    if (chart) chart.destroy();
    chart = SiteCharts.bar("exploreChart", b.labels, [{ label: names[metric], data: b[metric] }], {
      indexAxis: b.labels.length > 6 ? "y" : "x",
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return fmt(metric, c.parsed[b.labels.length > 6 ? "x" : "y"]); } } } },
      scales: { x: { grid: { display: false }, beginAtZero: true }, y: { beginAtZero: true } } });
    var body = document.querySelector("#exploreTable tbody"); body.textContent = "";
    document.getElementById("thGroup").textContent = b.title;
    b.labels.forEach(function (l, i) {
      var tr = document.createElement("tr");
      [[l, l, ""], [b.bookings[i], fmt("bookings", b.bookings[i]), "text-end num"],
       [b.cancel[i], b.cancel[i] + "%", "text-end num"], [b.rate[i], "€" + b.rate[i], "text-end num"]].forEach(function (c) {
        var td = document.createElement("td"); td.dataset.v = c[0]; td.textContent = c[1]; td.className = c[2]; tr.appendChild(td); });
      body.appendChild(tr);
    });
  }
  Seg.on(document.getElementById("groupBy"), function (v) { group = +v; draw(); });
  Seg.on(document.getElementById("measure"), function (v) { metric = v; draw(); });
  draw();
})();
