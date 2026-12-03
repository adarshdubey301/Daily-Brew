async function loadOfferBanner() {
  const banner = document.getElementById("promo-banner");
  if (!banner) return;

  try {
    const res = await fetch("/api/offers");
    if (!res.ok) return;
    const data = await res.json();
    const offers = Array.isArray(data.offers) ? data.offers : [];
    if (offers.length === 0) {
      banner.classList.add("hidden");
      return;
    }

    const offer = offers[0];
    banner.innerHTML = "";
    const text = document.createElement("span");
    text.textContent = `${offer.title} — ${offer.description} Use code:`;
    const code = document.createElement("span");
    code.className = "promo-code";
    code.textContent = offer.coupon_code || "";
    banner.appendChild(text);
    if (offer.coupon_code) {
      banner.appendChild(code);
    }
    banner.classList.remove("hidden");
  } catch (_) {
    banner.classList.add("hidden");
  }
}

function setupMobileNav() {
  const btn = document.getElementById("nav-toggle");
  const links = document.getElementById("nav-links");
  if (!btn || !links) return;
  btn.addEventListener("click", () => {
    const isOpen = links.classList.toggle("open");
    btn.setAttribute("aria-expanded", String(isOpen));
  });
}

function formatDiscountPercent(price, mrp) {
  if (!mrp || mrp <= price) return 0;
  return Math.round(((mrp - price) / mrp) * 100);
}

function renderProductCard(product) {
  const discount = formatDiscountPercent(product.price, product.mrp);
  const card = document.createElement("article");
  card.className = "card product-card";

  const imgWrap = document.createElement("div");
  imgWrap.className = "product-img-wrap";
  const img = document.createElement("img");
  img.src = product.images?.primary || "/assets/classic-cold-brew.svg";
  img.alt = product.images?.alt || product.name || "Daily Brew Product";
  imgWrap.appendChild(img);

  if (product.badge) {
    const badge = document.createElement("span");
    badge.className = "badge";
    badge.textContent = product.badge;
    imgWrap.appendChild(badge);
  }

  const title = document.createElement("h3");
  title.textContent = product.name || "Daily Brew Coffee";

  const pack = document.createElement("p");
  pack.style.color = "var(--muted)";
  pack.style.fontSize = "0.9rem";
  pack.textContent = product.pack_size || "";

  const desc = document.createElement("p");
  desc.textContent = product.tagline || product.description || "";

  const priceRow = document.createElement("div");
  priceRow.className = "price-row";
  const priceEl = document.createElement("span");
  priceEl.className = "price-current";
  priceEl.textContent = `₹${product.price}`;
  priceRow.appendChild(priceEl);

  if (product.mrp && product.mrp > product.price) {
    const mrpEl = document.createElement("span");
    mrpEl.className = "price-mrp";
    mrpEl.textContent = `₹${product.mrp}`;
    priceRow.appendChild(mrpEl);
  }

  if (discount > 0) {
    const discEl = document.createElement("span");
    discEl.className = "price-discount";
    discEl.textContent = `${discount}% OFF`;
    priceRow.appendChild(discEl);
  }

  const link = document.createElement("a");
  link.className = "btn btn-primary";
  link.href = `/product.html?id=${encodeURIComponent(product.id)}`;
  link.textContent = "View Details";

  card.append(imgWrap, title, pack, desc, priceRow, link);
  return card;
}

document.addEventListener("DOMContentLoaded", () => {
  setupMobileNav();
  loadOfferBanner();
});
