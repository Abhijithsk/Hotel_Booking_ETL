/* Chart.js helpers that follow the site theme. Categorical order: blue, orange, aqua, yellow, magenta. */
window.SiteCharts = (function () {
  var COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"], charts = [];
  function css(v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); }
  function base() {
    Chart.defaults.font.family = '"Instrument Sans", system-ui, sans-serif';
    Chart.defaults.color = css("--muted"); Chart.defaults.borderColor = css("--line");
  }
  function make(id, cfg) {
    base(); var el = document.getElementById(id); if (!el) return null;
    cfg.options = Object.assign({ responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: cfg.data.datasets.length > 1, position: "top",
        labels: { usePointStyle: true, boxWidth: 8 } } } }, cfg.options || {});
    var c = new Chart(el, cfg); charts.push(c); return c;
  }
  function datasets(series, extra) {
    return series.map(function (s, i) {
      return Object.assign({ label: s.label, data: s.data, backgroundColor: s.color || COLORS[i],
        borderColor: s.color || COLORS[i] }, extra);
    });
  }
  return {
    colors: COLORS,
    brass: function () { return css("--brass"); },
    refresh: function () { base(); charts.forEach(function (c) { c.update(); }); },
    line: function (id, labels, series, opts) {
      return make(id, { type: "line", data: { labels: labels, datasets: datasets(series,
        { tension: .35, pointRadius: 0, borderWidth: 2, pointHoverRadius: 5, fill: false }) },
        options: Object.assign({ interaction: { mode: "index", intersect: false } }, opts) });
    },
    bar: function (id, labels, series, opts, plugins) {
      return make(id, { type: "bar", plugins: plugins || [], data: { labels: labels,
        datasets: datasets(series, { borderRadius: 4, maxBarThickness: 40 }) }, options: opts });
    },
    radar: function (id, labels, series, opts) {
      return make(id, { type: "radar", data: { labels: labels, datasets: datasets(series,
        { fill: true, backgroundColor: "transparent", borderWidth: 2, pointRadius: 3 }) }, options: opts });
    },
    referenceLine: function (value, label) {
      return { id: "ref", afterDatasetsDraw: function (chart) {
        var x = chart.scales.x.getPixelForValue(value), a = chart.chartArea, c = chart.ctx;
        c.save(); c.strokeStyle = css("--text"); c.setLineDash([5, 4]); c.beginPath();
        c.moveTo(x, a.top); c.lineTo(x, a.bottom); c.stroke(); c.setLineDash([]);
        c.fillStyle = css("--muted"); c.font = "12px sans-serif"; c.fillText(label, x + 4, a.bottom - 6);
        c.restore(); } };
    }
  };
})();
