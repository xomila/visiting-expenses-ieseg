// Small comforts only: every page also works without JavaScript.
document.addEventListener("DOMContentLoaded", () => {
  // Buttons that take a few seconds (reading a receipt) say so, and cannot be clicked twice.
  document.querySelectorAll("form[data-busy]").forEach((form) => {
    form.addEventListener("submit", () => {
      const button = form.querySelector("button[type=submit]");
      if (button) { button.disabled = true; button.textContent = form.dataset.busy; }
    });
  });

  // Table rows with data-href open their page when clicked.
  document.querySelectorAll("tr[data-href]").forEach((row) => {
    row.classList.add("clickable");
    row.addEventListener("click", (event) => {
      if (event.target.closest("a, button, form")) return;
      window.location = row.dataset.href;
    });
  });
});
