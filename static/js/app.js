document.querySelectorAll("[data-toggle-sidebar]").forEach(function (b) {
  b.addEventListener("click", function () { document.querySelector(".sidebar").classList.toggle("open"); });
});
document.querySelectorAll("form[data-confirm]").forEach(function (f) {
  f.addEventListener("submit", function (e) { if (!confirm(f.dataset.confirm)) e.preventDefault(); });
});
