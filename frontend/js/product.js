function populateList(el, items) {
  el.innerHTML = "";
  (items || []).forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    el.appendChild(li);
  });
}

async function renderProductPage(productId) {
  const shell = document.getElementById("product-detail-shell");
  const errorBox = document.getElementById("product-error");

  try {
    const res = await fetch(`/api/products/${encodeURIComponent(productId)}`);
    if (!res.ok) throw new Error("Product not found");
    const p = await res.json();

    document.title = `${p.name} — Daily Brew`;
    document.getElementById("detail-img").src = p.images?.primary || "/assets/classic-cold-brew.svg";
    document.getElementById("detail-img").alt = p.images?.alt || p.name;
    document.getElementById("detail-name").textContent = p.name;
    document.getElementById("detail-pack").textContent = `${p.pack_size || ""} • ${p.caffeine_per_bottle_mg || 150} mg caffeine / bottle`;
    document.getElementById("detail-desc").textContent = p.description || "";

    document.getElementById("detail-price").textContent = `₹${p.price}`;
    const mrpEl = document.getElementById("detail-mrp");
    const discEl = document.getElementById("detail-discount");
    const discount = formatDiscountPercent(p.price, p.mrp);
    mrpEl.textContent = p.mrp ? `₹${p.mrp}` : "";
    discEl.textContent = discount > 0 ? `Save ${discount}%` : "";
    discEl.style.display = discount > 0 ? "inline-block" : "none";

    populateList(document.getElementById("detail-benefits"), p.benefits);
    populateList(document.getElementById("detail-ingredients"), p.ingredients);
    populateList(document.getElementById("detail-serve"), p.how_to_serve);

    const faqWrap = document.getElementById("detail-faqs");
    faqWrap.innerHTML = "";
    (p.faqs || []).forEach((faq) => {
      const div = document.createElement("div");
      div.className = "faq-item";
      const q = document.createElement("div");
      q.className = "faq-q";
      q.textContent = faq.question;
      const a = document.createElement("p");
      a.textContent = faq.answer;
      div.append(q, a);
      faqWrap.appendChild(div);
    });

    const revWrap = document.getElementById("detail-reviews");
    revWrap.innerHTML = "";
    (p.reviews || []).forEach((rev) => {
      const card = document.createElement("div");
      card.className = "card";
      const head = document.createElement("strong");
      head.textContent = `${rev.author} • ${"★".repeat(rev.rating || 5)}`;
      const body = document.createElement("p");
      body.style.marginTop = "6px";
      body.textContent = rev.comment;
      card.append(head, body);
      revWrap.appendChild(card);
    });

    shell.style.display = "block";
    errorBox.style.display = "none";
  } catch (_) {
    shell.style.display = "none";
    errorBox.style.display = "block";
    errorBox.textContent = "Requested product could not be found. Please choose a product from the catalog.";
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  const selector = document.getElementById("product-switcher");
  const params = new URLSearchParams(window.location.search);
  let selectedId = params.get("id") || "classic-cold-brew";

  try {
    const res = await fetch("/api/products");
    if (res.ok) {
      const data = await res.json();
      const products = Array.isArray(data.products) ? data.products : [];
      if (selector && products.length > 0) {
        selector.innerHTML = "";
        products.forEach((prod) => {
          const opt = document.createElement("option");
          opt.value = prod.id;
          opt.textContent = `${prod.name} (₹${prod.price})`;
          if (prod.id === selectedId) opt.selected = true;
          selector.appendChild(opt);
        });
        selector.addEventListener("change", (e) => {
          const nextId = e.target.value;
          const url = new URL(window.location.href);
          url.searchParams.set("id", nextId);
          window.history.replaceState({}, "", url.toString());
          renderProductPage(nextId);
        });
      }
    }
  } catch (_) {}

  renderProductPage(selectedId);
});
