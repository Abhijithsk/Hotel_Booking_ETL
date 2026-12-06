(function () {
  var data = JSON.parse(document.getElementById("page-data").textContent);
  var text = { "Families": "Travel with children. They book more nights and pay more.",
    "Loyal repeat guests": "Come back often and almost never cancel.",
    "Long-wait bookings": "Spend a long time on a waiting list.",
    "Direct and company bookers": "Book directly or through a company.",
    "Standard agent bookings": "The typical booking made through an agent." };
  var helps = { silhouette: "How well separated the groups are. Higher is better.",
    stability_ari: "How similar the groups stay when the model is run again. 1 means identical.",
    davies_bouldin: "How much the groups overlap. Lower is better." };
  var names = { silhouette: "Silhouette", stability_ari: "Stability", davies_bouldin: "Davies-Bouldin" };
  var score, seg, metric = "silhouette";
  function scores() {
    if (score) score.destroy();
    document.getElementById("scoreHelp").textContent = helps[metric];
    var use = data.models.filter(function (m) { return m[metric] !== null; });
    score = SiteCharts.bar("scoreChart", use.map(function (m) { return m.label; }), [{ label: names[metric], data: use.map(function (m) { return m[metric]; }) }], {
      plugins: { legend: { display: false } }, scales: { x: { grid: { display: false } }, y: { beginAtZero: true } } });
    score.data.datasets[0].backgroundColor = use.map(function (m) { return m.model === "kmeans" ? SiteCharts.brass() : SiteCharts.colors[0]; });
    score.update();
  }
  function show(cluster) {
    var d = data.details.filter(function (x) { return x.cluster === cluster; })[0]; if (!d) return;
    document.querySelectorAll("#segTabs .seg-tab").forEach(function (t) { t.setAttribute("aria-selected", String(+t.dataset.cluster === cluster)); });
    document.getElementById("segName").textContent = d.name; document.getElementById("segText").textContent = text[d.name] || "";
    if (seg) seg.destroy();
    seg = SiteCharts.bar("segChart", d.features.map(function (f) { return f.label; }), [{ label: "Compared with average", data: d.features.map(function (f) { return Math.min(f.ratio, 4); }) }], {
      indexAxis: "y", plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return d.features[c.dataIndex].ratio + "× the average"; } } } },
      scales: { x: { beginAtZero: true, max: 4, title: { display: true, text: "Times the average booking" } }, y: { grid: { display: false }, ticks: { autoSkip: false } } } },
      [SiteCharts.referenceLine(1, "average")]);
    var body = document.querySelector("#segTable tbody"); body.textContent = "";
    d.features.forEach(function (f) {
      var tr = document.createElement("tr");
      [[f.label, ""], [f.value, "text-end num"], [f.average, "text-end num muted"]].forEach(function (c) {
        var td = document.createElement("td"); td.textContent = c[0]; td.className = c[1]; tr.appendChild(td); });
      body.appendChild(tr);
    });
  }
  Seg.on(document.getElementById("scoreSeg"), function (v) { metric = v; scores(); });
  document.getElementById("segTabs").addEventListener("click", function (e) {
    var t = e.target.closest(".seg-tab"); if (t) { show(+t.dataset.cluster); history.replaceState(null, "", "#segment-" + t.dataset.cluster); }
  });
  scores();
  var m = /segment-(\d+)/.exec(location.hash);
  show(m ? +m[1] : data.details[0].cluster);
})();
