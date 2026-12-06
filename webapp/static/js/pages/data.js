(function () {
  var c = JSON.parse(document.getElementById("page-data").textContent).countries;
  SiteCharts.bar("countryChart", c.map(function (x) { return x.country; }), [
    { label: "Bookings", data: c.map(function (x) { return x.bookings; }) }], {
    plugins: { legend: { display: false }, tooltip: { callbacks: { afterLabel: function (i) { return c[i.dataIndex].cancel + "% cancelled"; } } } },
    scales: { x: { grid: { display: false } }, y: { beginAtZero: true, title: { display: true, text: "Bookings" } } } });
})();
