// Gemensamma klient-hjälpare.

function showToast(message, kind = "info") {
  const el = document.createElement("div");
  el.className = `alert alert-${kind} position-fixed top-0 start-50 translate-middle-x mt-3`;
  el.style.zIndex = "1080";
  el.textContent = message;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

function escapeHtml(s) {
  const div = document.createElement("div");
  div.textContent = s ?? "";
  return div.innerHTML;
}
