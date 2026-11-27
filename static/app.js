const state = {
  products: [],
  categories: ["All"],
  category: "All",
  query: "",
  cart: [],
  user: null,
  token: localStorage.getItem("zappy_token"),
  authMode: "login",
  toastTimer: null
};

const $ = (selector) => document.querySelector(selector);
const money = (value) => `$${Number(value).toFixed(2)}`;
const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (char) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
})[char]);

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  const response = await fetch(path, { ...options, headers });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && state.token) signOut(false);
    throw new Error(payload.error || "Something went wrong. Please try again.");
  }
  return payload;
}

function showToast(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => toast.classList.remove("visible"), 2500);
}

function saveGuestCart() {
  if (!state.user) {
    localStorage.setItem("zappy_cart", JSON.stringify(
      state.cart.map(({ id, quantity }) => ({ id, quantity }))
    ));
  }
}

function setCart(items) {
  state.cart = items;
  saveGuestCart();
  renderCart();
}

function getGuestCart() {
  try {
    const saved = JSON.parse(localStorage.getItem("zappy_cart") || "[]");
    if (!Array.isArray(saved)) return [];
    return saved.flatMap((entry) => {
      const product = state.products.find((item) => item.id === entry.id);
      const quantity = Number(entry.quantity);
      return product && Number.isInteger(quantity) && quantity > 0
        ? [{ ...product, quantity: Math.min(99, quantity) }]
        : [];
    });
  } catch {
    return [];
  }
}

async function syncAccountCart() {
  const saved = getGuestCart();
  if (saved.length) {
    for (const item of saved) {
      await api("/api/v1/cart/items", {
        method: "POST",
        body: JSON.stringify({ product_id: item.id, quantity: item.quantity })
      });
    }
    localStorage.removeItem("zappy_cart");
  }
  const result = await api("/api/v1/cart");
  state.cart = result.items;
  renderCart();
}

function renderCategories() {
  $("#category-list").innerHTML = state.categories.map((category) => `
    <button class="category-chip ${category === state.category ? "active" : ""}"
      type="button" data-category="${escapeHtml(category)}">${escapeHtml(category)}</button>
  `).join("");
}

function renderProducts() {
  const query = state.query.trim().toLowerCase();
  const products = state.products.filter((product) => {
    const categoryMatch = state.category === "All" || product.category === state.category;
    const queryMatch = !query || `${product.name} ${product.description} ${product.category}`.toLowerCase().includes(query);
    return categoryMatch && queryMatch;
  });
  const grid = $("#product-grid");
  grid.innerHTML = products.map((product) => {
    const inCart = state.cart.find((item) => item.id === product.id)?.quantity || 0;
    return `
      <article class="product-card">
        <div class="product-visual" style="background-color:${escapeHtml(product.color)}">
          <span class="product-badge">${escapeHtml(product.description)}</span>
          <span class="product-emoji" aria-hidden="true">${escapeHtml(product.emoji)}</span>
        </div>
        <div class="product-info">
          <div class="product-name-row">
            <h3 class="product-name">${escapeHtml(product.name)}</h3>
            <span class="product-price">${money(product.price)}</span>
          </div>
          <p class="product-meta">${escapeHtml(product.category)}</p>
          <div class="product-buy-row">
            <span class="product-unit">${escapeHtml(product.unit)}</span>
            <button class="add-button" type="button" data-add="${escapeHtml(product.id)}"
              aria-label="${inCart ? `${inCart} in basket; add another ${escapeHtml(product.name)}` : `Add ${escapeHtml(product.name)} to basket`}">+</button>
          </div>
        </div>
      </article>`;
  }).join("");
  $("#results-label").textContent = query ? `Results for “${state.query.trim()}”` : state.category === "All" ? "Fresh picks for you" : state.category;
  $("#results-count").textContent = `${products.length} ${products.length === 1 ? "item" : "items"}`;
  grid.classList.toggle("hidden", products.length === 0);
  $("#empty-state").classList.toggle("hidden", products.length > 0);
}

function renderCart() {
  const count = state.cart.reduce((sum, item) => sum + item.quantity, 0);
  const subtotal = state.cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
  const deliveryFee = subtotal === 0 || subtotal >= 35 ? 0 : 2.49;
  $("#cart-count").textContent = count;
  $("#mobile-cart-count").textContent = count;
  $("#mobile-bar-count").textContent = count;
  $("#mobile-bar-total").textContent = money(subtotal + deliveryFee);
  $("#cart-subtitle").textContent = count ? `${count} delicious ${count === 1 ? "pick" : "picks"} and counting.` : "A few good things go a long way.";
  $("#cart-empty").classList.toggle("hidden", count > 0);
  $("#cart-bottom").classList.toggle("hidden", count === 0);
  $("#cart-items").innerHTML = state.cart.map((item) => `
    <div class="cart-item">
      <div class="cart-item-art" style="background-color:${escapeHtml(item.color)}">${escapeHtml(item.emoji)}</div>
      <div class="cart-item-copy">
        <div class="cart-item-name">${escapeHtml(item.name)}</div>
        <div class="cart-item-unit">${escapeHtml(item.unit)}</div>
        <div class="cart-item-price">${money(item.price * item.quantity)}</div>
      </div>
      <div class="quantity-control">
        <button type="button" data-change="-1" data-id="${escapeHtml(item.id)}" aria-label="Remove one ${escapeHtml(item.name)}">−</button>
        <span>${item.quantity}</span>
        <button type="button" data-change="1" data-id="${escapeHtml(item.id)}" aria-label="Add one ${escapeHtml(item.name)}">+</button>
      </div>
    </div>
  `).join("");
  $("#subtotal").textContent = money(subtotal);
  $("#delivery-price").textContent = deliveryFee ? money(deliveryFee) : "Free";
  $("#total").textContent = money(subtotal + deliveryFee);
  const progress = Math.min(100, (subtotal / 35) * 100);
  $("#delivery-progress").style.width = `${progress}%`;
  $("#delivery-message").textContent = subtotal >= 35
    ? "You've unlocked free delivery!"
    : `You're ${money(35 - subtotal)} away from free delivery`;
  renderProducts();
}

async function addToCart(productId) {
  const product = state.products.find((item) => item.id === productId);
  if (!product) return;
  try {
    if (state.user) {
      await api("/api/v1/cart/items", {
        method: "POST", body: JSON.stringify({ product_id: productId, quantity: 1 })
      });
      await syncAccountCart();
    } else {
      const existing = state.cart.find((item) => item.id === productId);
      if (existing) existing.quantity = Math.min(99, existing.quantity + 1);
      else state.cart.push({ ...product, quantity: 1 });
      setCart(state.cart);
    }
    showToast(`${product.name} added to your basket`);
  } catch (error) {
    showToast(error.message);
  }
}

async function changeQuantity(productId, delta) {
  const item = state.cart.find((entry) => entry.id === productId);
  if (!item) return;
  const next = item.quantity + delta;
  try {
    if (state.user) {
      if (next <= 0) {
        await api(`/api/v1/cart/items/${encodeURIComponent(productId)}`, { method: "DELETE" });
      } else {
        await api(`/api/v1/cart/items/${encodeURIComponent(productId)}`, {
          method: "PATCH", body: JSON.stringify({ quantity: next })
        });
      }
      await syncAccountCart();
    } else {
      if (next <= 0) state.cart = state.cart.filter((entry) => entry.id !== productId);
      else item.quantity = next;
      setCart(state.cart);
    }
  } catch (error) {
    showToast(error.message);
  }
}

function openModal(id) {
  $(id).classList.remove("hidden");
  document.body.style.overflow = "hidden";
}

function closeModal(modal) {
  modal.classList.add("hidden");
  if (![...document.querySelectorAll(".modal-backdrop")].some((item) => !item.classList.contains("hidden"))) {
    document.body.style.overflow = "";
  }
}

function setAuthMode(mode) {
  state.authMode = mode;
  const register = mode === "register";
  $("#login-tab").classList.toggle("active", !register);
  $("#register-tab").classList.toggle("active", register);
  $("#name-field").classList.toggle("hidden", !register);
  $("#auth-name").required = register;
  $("#auth-password").autocomplete = register ? "new-password" : "current-password";
  $("#auth-title").textContent = register ? "Your fresh start starts here." : "Welcome to the fresh side.";
  $("#auth-intro").textContent = register ? "Create your account and let's get the good stuff moving." : "Sign in to pick up right where you left off.";
  $("#auth-submit").innerHTML = register ? "Create my account <span>→</span>" : "Sign in <span>→</span>";
  $("#auth-error").classList.add("hidden");
}

function openAuth() {
  setAuthMode("login");
  $("#auth-form").reset();
  openModal("#auth-modal");
}

async function signOut(showMessage = true) {
  state.token = null;
  state.user = null;
  localStorage.removeItem("zappy_token");
  state.cart = getGuestCart();
  $("#account-label").textContent = "Sign in";
  $("#account-button").title = "Sign in";
  renderCart();
  if (showMessage) showToast("You've been signed out");
}

async function handleAuth(event) {
  event.preventDefault();
  const submit = $("#auth-submit");
  const errorBox = $("#auth-error");
  errorBox.classList.add("hidden");
  submit.disabled = true;
  submit.textContent = state.authMode === "register" ? "Creating your account…" : "Signing you in…";
  const payload = {
    email: $("#auth-email").value.trim(),
    password: $("#auth-password").value
  };
  if (state.authMode === "register") payload.name = $("#auth-name").value.trim();
  try {
    const endpoint = state.authMode === "register" ? "/api/v1/auth/register" : "/api/v1/auth/login";
    const result = await api(endpoint, { method: "POST", body: JSON.stringify(payload) });
    state.token = result.token;
    state.user = result.user;
    localStorage.setItem("zappy_token", state.token);
    $("#account-label").textContent = result.user.name.split(/\s+/)[0];
    $("#account-button").title = "Sign out";
    await syncAccountCart();
    closeModal($("#auth-modal"));
    showToast(`Good to see you, ${result.user.name.split(/\s+/)[0]}!`);
  } catch (error) {
    errorBox.textContent = error.message;
    errorBox.classList.remove("hidden");
  } finally {
    submit.disabled = false;
    submit.innerHTML = state.authMode === "register" ? "Create my account <span>→</span>" : "Sign in <span>→</span>";
  }
}

async function checkout() {
  if (!state.user) {
    openAuth();
    showToast("Sign in to finish your order");
    return;
  }
  const address = $("#delivery-address").value.trim();
  if (!address) {
    $("#delivery-address").focus();
    showToast("Add a delivery address to continue");
    return;
  }
  const button = $("#checkout-button");
  button.disabled = true;
  button.querySelector("span").textContent = "Placing your order…";
  try {
    const key = globalThis.crypto?.randomUUID
      ? crypto.randomUUID()
      : `zappy-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
    const result = await api("/api/v1/checkout", {
      method: "POST",
      headers: { "Idempotency-Key": key },
      body: JSON.stringify({ address })
    });
    state.cart = [];
    localStorage.removeItem("zappy_cart");
    renderCart();
    $("#success-message").textContent = `Order #${result.order.id.slice(0, 8)} is confirmed. We've got your fresh picks.`;
    $("#delivery-address").value = "";
    $("#cart-panel").classList.remove("mobile-open");
    openModal("#success-modal");
  } catch (error) {
    showToast(error.message);
  } finally {
    button.disabled = false;
    button.querySelector("span").textContent = "Continue to checkout";
  }
}

async function showOrders() {
  if (!state.user) {
    openAuth();
    return;
  }
  const list = $("#orders-list");
  list.innerHTML = '<div class="orders-empty">Loading your orders…</div>';
  openModal("#orders-modal");
  try {
    const result = await api("/api/v1/orders");
    if (!result.orders.length) {
      list.innerHTML = '<div class="orders-empty">No orders just yet. Your next delicious one is a few taps away.</div>';
      return;
    }
    list.innerHTML = result.orders.map((order) => {
      const date = new Date(order.created_at).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
      const products = order.items.map((item) => `${item.emoji} ${escapeHtml(item.name)} × ${item.quantity}`).join(" · ");
      return `<article class="order-card">
        <div class="order-topline"><span>Order #${escapeHtml(order.id.slice(0, 8))}</span><span class="order-status">${escapeHtml(order.status)}</span></div>
        <div class="order-detail">${escapeHtml(date)} · ${money(order.total)}<br>${products}<br>Delivering to ${escapeHtml(order.address)}</div>
      </article>`;
    }).join("");
  } catch (error) {
    list.innerHTML = `<div class="orders-empty">${escapeHtml(error.message)}</div>`;
  }
}

function bindEvents() {
  $("#category-list").addEventListener("click", (event) => {
    const button = event.target.closest("[data-category]");
    if (!button) return;
    state.category = button.dataset.category;
    renderCategories();
    renderProducts();
  });
  $("#product-grid").addEventListener("click", (event) => {
    const button = event.target.closest("[data-add]");
    if (button) addToCart(button.dataset.add);
  });
  $("#cart-items").addEventListener("click", (event) => {
    const button = event.target.closest("[data-change]");
    if (button) changeQuantity(button.dataset.id, Number(button.dataset.change));
  });
  $("#search-input").addEventListener("input", (event) => {
    state.query = event.target.value;
    renderProducts();
  });
  $("#clear-filters").addEventListener("click", () => {
    state.category = "All";
    state.query = "";
    $("#search-input").value = "";
    renderCategories();
    renderProducts();
  });
  $("#account-button").addEventListener("click", () => state.user ? signOut() : openAuth());
  $("#orders-button").addEventListener("click", showOrders);
  $("#checkout-button").addEventListener("click", checkout);
  $("#auth-form").addEventListener("submit", handleAuth);
  $("#login-tab").addEventListener("click", () => setAuthMode("login"));
  $("#register-tab").addEventListener("click", () => setAuthMode("register"));
  $("#mobile-cart-button").addEventListener("click", () => $("#cart-panel").classList.toggle("mobile-open"));
  $("#mobile-view-cart").addEventListener("click", () => $("#cart-panel").classList.toggle("mobile-open"));
  document.querySelectorAll("[data-close-modal]").forEach((button) => {
    button.addEventListener("click", () => closeModal(button.closest(".modal-backdrop")));
  });
  document.querySelectorAll(".modal-backdrop").forEach((modal) => {
    modal.addEventListener("click", (event) => {
      if (event.target === modal) closeModal(modal);
    });
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      document.querySelectorAll(".modal-backdrop:not(.hidden)").forEach(closeModal);
      $("#cart-panel").classList.remove("mobile-open");
    }
    if (event.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
      event.preventDefault();
      $("#search-input").focus();
    }
  });
}

async function init() {
  bindEvents();
  try {
    const [catalog, categories] = await Promise.all([
      api("/api/v1/catalog/products"),
      api("/api/v1/catalog/categories")
    ]);
    state.products = catalog.products;
    state.categories = categories.categories;
    renderCategories();
    if (state.token) {
      try {
        const account = await api("/api/v1/auth/me");
        state.user = account.user;
        $("#account-label").textContent = account.user.name.split(/\s+/)[0];
        $("#account-button").title = "Sign out";
        await syncAccountCart();
      } catch {
        state.token = null;
        state.user = null;
        localStorage.removeItem("zappy_token");
        state.cart = getGuestCart();
      }
    } else {
      state.cart = getGuestCart();
    }
    renderCart();
  } catch (error) {
    $("#product-grid").innerHTML = "";
    $("#empty-state").classList.remove("hidden");
    $("#empty-state").querySelector("h3").textContent = "We’re having a little moment";
    $("#empty-state").querySelector("p").textContent = error.message;
  }
}

init();
