"use strict";

(() => {
  const key = "senal-ia-theme";
  const device = matchMedia("(prefers-color-scheme: dark)");
  function preference() {
    try {
      const value = localStorage.getItem(key);
      return value === "light" || value === "dark" ? value : null;
    } catch {
      return null;
    }
  }
  function apply(theme) {
    const dark = theme === "dark";
    document.documentElement.dataset.theme = theme;
    document.querySelector('meta[name="theme-color"]').content = dark ? "#101723" : "#f6f8fc";
    const control = document.getElementById("theme-switch");
    if (control) {
      control.setAttribute("aria-pressed", String(dark));
      document.getElementById("theme-label").textContent = dark ? "Modo claro" : "Modo oscuro";
    }
  }
  function systemTheme() {
    return device.matches ? "dark" : "light";
  }
  apply(preference() || systemTheme());
  document.addEventListener("DOMContentLoaded", () => {
    apply(preference() || systemTheme());
    document.getElementById("theme-switch").addEventListener("click", () => {
      const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      try { localStorage.setItem(key, theme); } catch { /* The current page can still switch. */ }
      apply(theme);
    });
    device.addEventListener("change", () => {
      if (!preference()) apply(systemTheme());
    });
  });
})();
