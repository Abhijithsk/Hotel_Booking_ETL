(function () {
  var rows = JSON.parse(document.getElementById("page-data").textContent).clf;
  var names = { roc_auc: "ROC-AUC", accuracy: "Accuracy", f1: "F1", recall: "Recall", precision: "Precision" };
  var chart, radar, metric = "roc_auc";
  function bars() {
    var best = Math.max.apply(null, rows.map(function (r) { return r[metric]; }));
    if (chart) chart.destroy();
    chart = SiteCharts.bar("metricChart", rows.map(function (r) { return r.label; }), [{
      label: names[metric], data: rows.map(function (r) { return r[metric]; }) }], {
      plugins: { legend: { display: false } },
      scales: { x: { grid: { display: false } }, y: { min: 0, max: 1, title: { display: true, text: names[metric] } } } });
    chart.data.datasets[0].backgroundColor = rows.map(function (r) { return r[metric] === best ? SiteCharts.brass() : SiteCharts.colors[0]; });
    chart.update();
  }
  function spider() {
    var picked = Array.prototype.filter.call(document.querySelectorAll("#radarPick input"), function (i) { return i.checked; });
    if (radar) radar.destroy();
    radar = SiteCharts.radar("radarChart", ["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
      picked.map(function (i, n) { var r = rows[+i.value]; return { label: r.label, color: SiteCharts.colors[n],
        data: [r.accuracy, r.precision, r.recall, r.f1, r.roc_auc] }; }),
      { scales: { r: { min: 0.3, max: 1, ticks: { backdropColor: "transparent" } } } });
  }
  Seg.on(document.getElementById("metricSeg"), function (v) { metric = v; bars(); });
  document.getElementById("radarPick").addEventListener("change", function (e) {
    var on = document.querySelectorAll("#radarPick input:checked");
    if (on.length > 3) { e.target.checked = false; Toast.show("Pick up to three models"); return; }
    spider();
  });
  bars(); spider();
})();
