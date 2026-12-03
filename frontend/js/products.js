document.addEventListener("DOMContentLoaded", async () => {
  const container = document.getElementById("products-grid");
  if (!container) return;

  try {
    const res = await fetch("/api/products");
    if (!res.ok) throw new Error("Failed to load products");
    const data = await res.json();
    const products = Array.isArray(data.products) ? data.products : [];
    container.innerHTML = "";
    if (products.length === 0) {
      container.innerHTML = '<div class="empty-state">No products found.</div>';
      return;
    }
    products.forEach((p) => container.appendChild(renderProductCard(p)));
  } catch (_) {
    container.innerHTML = '<div class="status-error">Could not load product catalog. Please refresh.</div>';
  }
});
