/**
 * main.js – Shared UI behaviour (sidebar toggle, keyboard shortcuts)
 */
document.addEventListener('DOMContentLoaded', () => {

  // ---- Mobile sidebar toggle ----
  const hamburger = document.getElementById('hamburger');
  const sidebar = document.getElementById('sidebar');
  if (hamburger && sidebar) {
    hamburger.addEventListener('click', () => sidebar.classList.toggle('open'));
    // Close sidebar on backdrop click
    document.addEventListener('click', (e) => {
      if (window.innerWidth <= 768
        && sidebar.classList.contains('open')
        && !sidebar.contains(e.target)
        && e.target !== hamburger) {
        sidebar.classList.remove('open');
      }
    });
  }

  // ---- Keyboard shortcuts ----
  document.addEventListener('keydown', (e) => {
    // Ctrl+1..5 → navigate pages
    if (e.ctrlKey) {
      const pages = ['/', '/upload', '/doubt', '/revision', '/questions', '/quiz'];
      const idx = parseInt(e.key, 10);
      if (idx >= 1 && idx <= pages.length) {
        e.preventDefault();
        window.location.href = pages[idx - 1];
      }
    }
  });

});

/**
 * Utility: Display a result box with success/error styling.
 */
function showResult(containerId, message, type = 'success') {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.textContent = message;
  el.className = `result-box ${type}`;
  el.style.display = 'block';
}

