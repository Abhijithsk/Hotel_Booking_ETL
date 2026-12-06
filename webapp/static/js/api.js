/* Talks to the prediction API. */
window.PredictApi = {
  verdict: function (risk) {
    return { Low: "Likely to show up", Medium: "Could go either way", High: "Likely to cancel" }[risk];
  },
  arrival: function (daysAhead) {
    var d = new Date(); d.setDate(d.getDate() + daysAhead);
    return d.toISOString().slice(0, 10);
  },
  send: function (values) {
    return fetch("/api/predict", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(values) })
      .then(function (r) { return r.json(); })
      .catch(function () { return { ok: false, message: "The server could not be reached." }; });
  }
};
