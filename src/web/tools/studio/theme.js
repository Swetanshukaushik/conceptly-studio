// Studio page: theme (split from index.html; classic script, shares the page's globals, loaded in order)
// ================= Theme Switcher (Dark, Gray, Light) =================
function initTheme() {
  const savedTheme = localStorage.getItem("conceptly_theme") || "dark";
  setTheme(savedTheme, false);
}

function setTheme(theme, save = true) {
  if (save) localStorage.setItem("conceptly_theme", theme);
  document.documentElement.classList.remove("theme-dark", "theme-gray", "theme-light");
  document.documentElement.classList.add(`theme-${theme}`);
  
  const btnDark = document.getElementById("theme_dark_btn");
  const btnGray = document.getElementById("theme_gray_btn");
  const btnLight = document.getElementById("theme_light_btn");

  if (btnDark) {
    btnDark.className = theme === 'dark' 
      ? "px-2 py-1 rounded-md text-xs font-semibold bg-brand-border text-white shadow-sm flex items-center space-x-1"
      : "px-2 py-1 rounded-md text-xs font-medium text-slate-400 hover:text-white flex items-center space-x-1 transition";
  }
  if (btnGray) {
    btnGray.className = theme === 'gray'
      ? "px-2 py-1 rounded-md text-xs font-semibold bg-slate-700 text-white shadow-sm flex items-center space-x-1"
      : "px-2 py-1 rounded-md text-xs font-medium text-slate-400 hover:text-white flex items-center space-x-1 transition";
  }
  if (btnLight) {
    btnLight.className = theme === 'light'
      ? "px-2 py-1 rounded-md text-xs font-semibold bg-slate-200 text-slate-900 shadow-sm flex items-center space-x-1"
      : "px-2 py-1 rounded-md text-xs font-medium text-slate-400 hover:text-white flex items-center space-x-1 transition";
  }
}

function openAboutModal() {
  document.getElementById("aboutModal").classList.remove("hidden");
  lucide.createIcons();
}
