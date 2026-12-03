(function () {
  var form = document.getElementById("dash-filters");
  var url = form.dataset.url;
  var charts = {};
  var fmt = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });
  var palette = ["#12343b", "#b7791f", "#3f8f8a", "#7a5c99", "#c2543a", "#6b8f3f"];

  function draw(id, type, items, label) {
    var box = document.getElementById(id).parentElement;
    var empty = box.querySelector(".chart-empty");
    if (charts[id]) { charts[id].destroy(); delete charts[id]; }
    if (!items.length) { empty.style.display = "flex"; document.getElementById(id).style.display = "none"; return; }
    empty.style.display = "none"; document.getElementById(id).style.display = "block";
    var round = type === "doughnut";
    charts[id] = new Chart(document.getElementById(id), {
      type: type,
      data: { labels: items.map(function (i) { return i.label; }),
              datasets: [{ label: label, data: items.map(function (i) { return i.value; }),
                           backgroundColor: round ? palette : "#12343b", borderColor: type === "line" ? "#b7791f" : undefined,
                           borderWidth: type === "line" ? 2 : 0, tension: .25 }] },
      options: { responsive: true, maintainAspectRatio: false,
                 plugins: { legend: { display: round } },
                 scales: round ? {} : { y: { beginAtZero: true } } }
    });
  }

  function load() {
    var qs = new URLSearchParams(new FormData(form)).toString();
    fetch(url + "?" + qs, { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (d) {
      document.getElementById("k-revenue").textContent = fmt.format(d.kpis.revenue);
      document.getElementById("k-count").textContent = d.kpis.sales_count;
      document.getElementById("k-paid").textContent = fmt.format(d.kpis.paid);
      document.getElementById("k-out").textContent = fmt.format(d.kpis.outstanding);
      document.getElementById("k-unpaid").textContent = d.kpis.unpaid_count;
      if (d.stock) {
        document.getElementById("k-low").textContent = d.stock.low;
        document.getElementById("k-empty").textContent = d.stock.out;
      }
      draw("c-daily", "line", d.daily, "Chiffre d'affaires");
      draw("c-cat", "doughnut", d.by_category, "Par catégorie");
      draw("c-top", "bar", d.top_products, "Quantités vendues");
      draw("c-method", "doughnut", d.by_method, "Paiements");
    });
  }
  form.addEventListener("change", load);
  form.addEventListener("submit", function (e) { e.preventDefault(); load(); });
  load();
})();
