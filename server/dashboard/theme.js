// before first paint: the saved theme (this browser only)
(() => {
  let t = "auto";
  try { t = localStorage.getItem("theme") || "auto"; } catch {}
  if (t !== "auto") document.documentElement.dataset.theme = t;
  window.setTheme = v => {
    if (v === "auto") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = v;
    try { localStorage.setItem("theme", v); } catch {}
    mark(v);
  };
  const mark = v => document.querySelectorAll("[data-theme-set]").forEach(b => b.setAttribute("aria-pressed", b.dataset.themeSet === v));
  addEventListener("DOMContentLoaded", () => {
    mark(t);
    document.querySelectorAll("[data-theme-set]").forEach(b => b.onclick = () => setTheme(b.dataset.themeSet));
  });
})();
