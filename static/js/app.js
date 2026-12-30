/**
 * Global UI interactions, Light/Dark theme persistence, and accessibility helpers.
 */
document.addEventListener("DOMContentLoaded", () => {
  initThemeToggle();
  initSidebarCollapse();
  initSearchShortcut();
  initAutoDismissAlerts();
  initConfirmModal();
  initFormLoadingButtons();
});

function getCurrentTheme() {
  return document.documentElement.getAttribute("data-theme") || "light";
}

function applyTheme(theme) {
  const safeTheme = theme === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", safeTheme);
  document.documentElement.setAttribute("data-bs-theme", safeTheme);
  localStorage.setItem("studyflow_theme", safeTheme);

  document.querySelectorAll(".js-theme-icon").forEach((icon) => {
    icon.className = safeTheme === "dark" ? "bi bi-sun-fill js-theme-icon" : "bi bi-moon-stars-fill js-theme-icon";
  });

  window.dispatchEvent(new CustomEvent("studyflow:themechange", { detail: { theme: safeTheme } }));
}

function initThemeToggle() {
  applyTheme(getCurrentTheme());
  document.querySelectorAll(".js-theme-toggle").forEach((btn) => {
    btn.addEventListener("click", () => {
      applyTheme(getCurrentTheme() === "dark" ? "light" : "dark");
    });
  });
}

function initSidebarCollapse() {
  const shell = document.getElementById("appShell");
  const sidebar = document.getElementById("desktopSidebar");
  const toggleBtn = document.getElementById("sidebarCollapseBtn");
  const storageKey = "studyflow_sidebar_collapsed";

  if (!shell || !sidebar || !toggleBtn) return;

  const applyCollapsed = (collapsed) => {
    shell.classList.toggle("sidebar-collapsed", collapsed);
    sidebar.classList.toggle("is-collapsed", collapsed);
  };

  if (localStorage.getItem(storageKey) === "true") {
    applyCollapsed(true);
  }

  toggleBtn.addEventListener("click", () => {
    const nextState = !sidebar.classList.contains("is-collapsed");
    applyCollapsed(nextState);
    localStorage.setItem(storageKey, String(nextState));
  });
}

function initSearchShortcut() {
  const searchInput = document.getElementById("globalSearchInput");
  if (!searchInput) return;

  document.addEventListener("keydown", (event) => {
    const targetTag = event.target.tagName;
    const isTyping = targetTag === "INPUT" || targetTag === "TEXTAREA" || event.target.isContentEditable;
    if (event.key === "/" && !isTyping) {
      event.preventDefault();
      searchInput.focus();
    }
  });
}

function initAutoDismissAlerts() {
  const alerts = document.querySelectorAll(".js-auto-dismiss");
  alerts.forEach((alertEl) => {
    setTimeout(() => {
      if (window.bootstrap && window.bootstrap.Alert) {
        window.bootstrap.Alert.getOrCreateInstance(alertEl).close();
      } else {
        alertEl.remove();
      }
    }, 5500);
  });
}

function initConfirmModal() {
  const modalEl = document.getElementById("globalConfirmModal");
  if (!modalEl) return;

  const messageEl = modalEl.querySelector("#confirmModalMessage");
  const formEl = modalEl.querySelector("#confirmModalForm");
  const titleEl = modalEl.querySelector("#confirmModalTitle");

  document.querySelectorAll("[data-confirm-action]").forEach((trigger) => {
    trigger.addEventListener("click", (event) => {
      event.preventDefault();
      if (titleEl && trigger.dataset.confirmTitle) {
        titleEl.textContent = trigger.dataset.confirmTitle;
      }
      if (messageEl && trigger.dataset.confirmMessage) {
        messageEl.textContent = trigger.dataset.confirmMessage;
      }
      if (formEl && trigger.dataset.confirmAction) {
        formEl.action = trigger.dataset.confirmAction;
      }
      window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
    });
  });
}

function initFormLoadingButtons() {
  document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("submit", () => {
      const submitBtn = form.querySelector("button[type='submit'][data-loading-text]");
      if (!submitBtn) return;
      const loadingText = submitBtn.dataset.loadingText || "Saving...";
      submitBtn.disabled = true;
      submitBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>${loadingText}`;
    });
  });
}
