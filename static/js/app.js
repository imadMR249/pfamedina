/** Utilitaires partagés AIRPRO MAROC : SVG compresseurs, formatage MAD, modales */

function formatMad(value) {
  const num = Number(value || 0);
  return num.toLocaleString("fr-FR", { minimumFractionDigits: 0, maximumFractionDigits: 2 }) + " MAD";
}

function getCompressorColor(type) {
  if (!type) return "#1D63DC";
  const t = type.toLowerCase();
  if (t.includes("vis")) return "#189457";
  if (t.includes("mobile")) return "#E5A011";
  if (t.includes("sans huile")) return "#0EA5E9";
  if (t.includes("pièce") || t.includes("piece")) return "#6D5BD0";
  return "#2563EB";
}

function renderCompressorSVG(type, size = "md") {
  const tankColor = getCompressorColor(type);
  const w = size === "lg" ? 280 : 155;
  const h = size === "lg" ? 185 : 102;
  return `
    <svg width="${w}" height="${h}" viewBox="0 0 280 185" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="20" y="142" width="240" height="12" rx="6" fill="#475569"/>
      <rect x="46" y="128" width="18" height="40" rx="9" fill="#1E293B"/>
      <rect x="204" y="128" width="18" height="40" rx="9" fill="#1E293B"/>
      <rect x="34" y="72" width="176" height="62" rx="31" fill="${tankColor}"/>
      <rect x="184" y="42" width="52" height="88" rx="14" fill="#475569"/>
      <rect x="196" y="20" width="28" height="22" rx="6" fill="#F5820D"/>
      <circle cx="76" cy="103" r="21" fill="#FFFFFF" stroke="#1E293B" stroke-width="4"/>
      <line x1="76" y1="103" x2="87" y2="91" stroke="#DC2626" stroke-width="3.5" stroke-linecap="round"/>
      <rect x="112" y="88" width="58" height="28" rx="7" fill="#0F2547"/>
      <circle cx="127" cy="102" r="6" fill="#22C55E"/>
      <circle cx="148" cy="102" r="6" fill="#F5820D"/>
    </svg>
  `;
}

function openDetailsModal(title, badge, description, price, compId) {
  const modal = document.getElementById("detailModal");
  if (!modal) return;
  document.getElementById("modalTitle").textContent = title;
  document.getElementById("modalBadge").textContent = badge;
  document.getElementById("modalDesc").textContent = description;
  document.getElementById("modalPrice").textContent = formatMad(price);
  const devisBtn = document.getElementById("modalDevisBtn");
  if (compId) {
    devisBtn.style.display = "inline-flex";
    devisBtn.href = `/devis?compresseur=${encodeURIComponent(compId)}`;
  } else {
    devisBtn.style.display = "none";
  }
  modal.classList.add("open");
}

function closeDetailsModal() {
  const modal = document.getElementById("detailModal");
  if (modal) modal.classList.remove("open");
}
