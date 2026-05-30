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

// Klientvalidering: rödmarkera ogiltiga obligatoriska fält, scrolla till och
// fokusera det första. Gäller alla formulär (sätt novalidate för att hoppa över).
document.addEventListener(
  "submit",
  (e) => {
    const form = e.target;
    if (!(form instanceof HTMLFormElement) || form.noValidate) return;
    if (form.checkValidity()) return;

    e.preventDefault();
    e.stopPropagation();
    form.querySelectorAll(".is-invalid").forEach((el) => el.classList.remove("is-invalid"));
    const invalid = form.querySelectorAll(":invalid");
    invalid.forEach((el) => el.classList.add("is-invalid"));
    const first = invalid[0];
    if (first) {
      first.scrollIntoView({ behavior: "smooth", block: "center" });
      first.focus({ preventScroll: true });
    }
    showToast("Fyll i de markerade fälten", "danger");
  },
  true
);

// Ta bort rödmarkering så fort fältet blir giltigt igen.
document.addEventListener("input", (e) => {
  const el = e.target;
  if (el.classList && el.classList.contains("is-invalid") && el.checkValidity()) {
    el.classList.remove("is-invalid");
  }
});
