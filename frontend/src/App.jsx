import { useCallback, useEffect, useMemo, useState } from "react";

const money = (value) => `$${Number(value).toFixed(2)}`;

async function api(path, options = {}, token = null) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(path, { ...options, headers });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || "Something went wrong. Please try again.");
  return payload;
}

function Icon({ name, className = "" }) {
  const common = {
    viewBox: "0 0 24 24",
    "aria-hidden": true,
    className
  };
  const paths = {
    bolt: <path d="M13.2 2.5 5.7 13h5.1l-.8 8.5L18.3 11h-5.2l.1-8.5Z" />,
    pin: <><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" /><circle cx="12" cy="10" r="2.5" /></>,
    orders: <path d="M4 5h16v15H4zM8 5V3h8v2M8 10h8M8 14h5" />,
    person: <><circle cx="12" cy="8" r="3.5" /><path d="M5 21a7 7 0 0 1 14 0" /></>,
    cart: <path d="M3 4h2l2.2 11.2a2 2 0 0 0 2 1.6h8.5a2 2 0 0 0 1.9-1.4L22 8H6M10 21h.01M18 21h.01" />,
    search: <><circle cx="10.8" cy="10.8" r="6.8" /><path d="m16 16 4.5 4.5" /></>,
    arrow: <path d="M5 12h14M13 6l6 6-6 6" />,
    lock: <><rect x="5" y="10" width="14" height="11" rx="2" /><path d="M8 10V7a4 4 0 1 1 8 0v3" /></>
  };
  return <svg {...common}>{paths[name]}</svg>;
}

function Brand({ footer = false }) {
  return (
    <a className={`brand${footer ? " footer-brand" : ""}`} href="/" aria-label="Zappy home">
      <span className="brand-mark"><Icon name="bolt" /></span>
      <span>zappy<span className="brand-period">.</span></span>
    </a>
  );
}

function ProductCard({ product, quantity, onAdd }) {
  return (
    <article className="product-card">
      <div className="product-visual" style={{ backgroundColor: product.color }}>
        <span className="product-badge">{product.description}</span>
        <span className="product-emoji" aria-hidden="true">{product.emoji}</span>
      </div>
      <div className="product-info">
        <div className="product-name-row">
          <h3 className="product-name">{product.name}</h3>
          <span className="product-price">{money(product.price)}</span>
        </div>
        <p className="product-meta">{product.category}</p>
        <div className="product-buy-row">
          <span className="product-unit">{product.unit}</span>
          <button
            className="add-button"
            type="button"
            onClick={() => onAdd(product.id)}
            aria-label={quantity ? `${quantity} in basket; add another ${product.name}` : `Add ${product.name} to basket`}
          >+</button>
        </div>
      </div>
    </article>
  );
}

function CartItem({ item, onChange }) {
  return (
    <div className="cart-item">
      <div className="cart-item-art" style={{ backgroundColor: item.color }}>{item.emoji}</div>
      <div className="cart-item-copy">
        <div className="cart-item-name">{item.name}</div>
        <div className="cart-item-unit">{item.unit}</div>
        <div className="cart-item-price">{money(item.price * item.quantity)}</div>
      </div>
      <div className="quantity-control">
        <button type="button" onClick={() => onChange(item.id, -1)} aria-label={`Remove one ${item.name}`}>−</button>
        <span>{item.quantity}</span>
        <button type="button" onClick={() => onChange(item.id, 1)} aria-label={`Add one ${item.name}`}>+</button>
      </div>
    </div>
  );
}

function AuthModal({ mode, setMode, onClose, onSubmit, busy, error }) {
  const register = mode === "register";
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  function submit(event) {
    event.preventDefault();
    onSubmit({ name: name.trim(), email: email.trim(), password });
  }

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <div className="modal-card auth-card" role="dialog" aria-modal="true" aria-labelledby="auth-title">
        <button className="modal-close" type="button" onClick={onClose} aria-label="Close dialog">×</button>
        <div className="modal-brand"><span className="brand-mark"><Icon name="bolt" /></span></div>
        <div className="modal-kicker">YOUR GOOD STUFF IS WAITING</div>
        <h2 id="auth-title">{register ? "Your fresh start starts here." : "Welcome to the fresh side."}</h2>
        <p className="modal-intro">{register ? "Create your account and let's get the good stuff moving." : "Sign in to pick up right where you left off."}</p>
        <div className="auth-tabs">
          <button className={`auth-tab${!register ? " active" : ""}`} type="button" onClick={() => setMode("login")}>Sign in</button>
          <button className={`auth-tab${register ? " active" : ""}`} type="button" onClick={() => setMode("register")}>Create account</button>
        </div>
        <form onSubmit={submit}>
          {register && <label className="form-field"><span>Your name</span><input autoComplete="name" required maxLength={80} value={name} onChange={(event) => setName(event.target.value)} placeholder="Jamie Parker" /></label>}
          <label className="form-field"><span>Email address</span><input type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" /></label>
          <label className="form-field"><span>Password</span><input type="password" autoComplete={register ? "new-password" : "current-password"} required minLength={8} maxLength={256} value={password} onChange={(event) => setPassword(event.target.value)} placeholder="At least 8 characters" /></label>
          {error && <div className="form-error" role="alert">{error}</div>}
          <button className="checkout-button auth-submit" type="submit" disabled={busy}>
            {busy ? (register ? "Creating your account…" : "Signing you in…") : (register ? "Create my account" : "Sign in")}
            <span>→</span>
          </button>
        </form>
        <p className="auth-footnote">By continuing, you agree to our Terms and Privacy Policy.</p>
      </div>
    </div>
  );
}

function OrdersModal({ orders, loading, error, onClose }) {
  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <div className="modal-card orders-card" role="dialog" aria-modal="true" aria-labelledby="orders-title">
        <button className="modal-close" type="button" onClick={onClose} aria-label="Close dialog">×</button>
        <div className="modal-kicker">YOUR ZAPPY HISTORY</div>
        <h2 id="orders-title">Orders, at a glance.</h2>
        <div className="orders-list">
          {loading && <div className="orders-empty">Loading your orders…</div>}
          {error && <div className="orders-empty">{error}</div>}
          {!loading && !error && !orders.length && <div className="orders-empty">No orders just yet. Your next delicious one is a few taps away.</div>}
          {!loading && !error && orders.map((order) => {
            const date = new Date(order.created_at).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
            const products = order.items.map((item) => `${item.emoji} ${item.name} × ${item.quantity}`).join(" · ");
            return (
              <article className="order-card" key={order.id}>
                <div className="order-topline"><span>Order #{order.id.slice(0, 8)}</span><span className="order-status">{order.status}</span></div>
                <div className="order-detail">{date} · {money(order.total)}<br />{products}<br />Delivering to {order.address}</div>
              </article>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function SuccessModal({ orderId, onClose }) {
  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <div className="modal-card success-card" role="dialog" aria-modal="true" aria-labelledby="success-title">
        <button className="modal-close" type="button" onClick={onClose} aria-label="Close dialog">×</button>
        <div className="success-icon">✓</div>
        <div className="modal-kicker">THAT WAS QUICK</div>
        <h2 id="success-title">Your order is on its way.</h2>
        <p>Order #{orderId} is confirmed. We've got your fresh picks.</p>
        <div className="success-delivery"><span>⚡</span><div><strong>Arriving in about 10 minutes</strong><small>We'll bring the good stuff right to you.</small></div></div>
        <button className="checkout-button" type="button" onClick={onClose}>Back to shopping <span>→</span></button>
      </div>
    </div>
  );
}

export default function App() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState(["All"]);
  const [category, setCategory] = useState("All");
  const [query, setQuery] = useState("");
  const [cart, setCart] = useState([]);
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem("zappy_token"));
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState("");
  const [modal, setModal] = useState(null);
  const [authMode, setAuthMode] = useState("login");
  const [authBusy, setAuthBusy] = useState(false);
  const [authError, setAuthError] = useState("");
  const [orders, setOrders] = useState([]);
  const [ordersLoading, setOrdersLoading] = useState(false);
  const [ordersError, setOrdersError] = useState("");
  const [address, setAddress] = useState("");
  const [checkoutBusy, setCheckoutBusy] = useState(false);
  const [successOrder, setSuccessOrder] = useState("");
  const [mobileCartOpen, setMobileCartOpen] = useState(false);
  const [toast, setToast] = useState("");

  const notify = useCallback((message) => setToast(message), []);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = window.setTimeout(() => setToast(""), 2500);
    return () => window.clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    document.body.style.overflow = modal ? "hidden" : "";
    return () => { document.body.style.overflow = ""; };
  }, [modal]);

  useEffect(() => {
    function handleKey(event) {
      if (event.key === "Escape") {
        setModal(null);
        setMobileCartOpen(false);
      }
      if (event.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
        event.preventDefault();
        document.querySelector("#search-input")?.focus();
      }
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, []);

  const readGuestCart = useCallback((catalog) => {
    try {
      const saved = JSON.parse(localStorage.getItem("zappy_cart") || "[]");
      if (!Array.isArray(saved)) return [];
      return saved.flatMap((entry) => {
        const product = catalog.find((item) => item.id === entry.id);
        const quantity = Number(entry.quantity);
        return product && Number.isInteger(quantity) && quantity > 0
          ? [{ ...product, quantity: Math.min(99, quantity) }]
          : [];
      });
    } catch {
      return [];
    }
  }, []);

  const syncAccountCart = useCallback(async (activeToken, catalog) => {
    const guestItems = readGuestCart(catalog);
    for (const item of guestItems) {
      await api("/api/v1/cart/items", {
        method: "POST",
        body: JSON.stringify({ product_id: item.id, quantity: item.quantity })
      }, activeToken);
    }
    if (guestItems.length) localStorage.removeItem("zappy_cart");
    const result = await api("/api/v1/cart", {}, activeToken);
    setCart(result.items);
  }, [readGuestCart]);

  useEffect(() => {
    let active = true;
    async function initialize() {
      try {
        const [catalog, categoryResult] = await Promise.all([
          api("/api/v1/catalog/products"),
          api("/api/v1/catalog/categories")
        ]);
        if (!active) return;
        setProducts(catalog.products);
        setCategories(categoryResult.categories);
        if (token) {
          try {
            const account = await api("/api/v1/auth/me", {}, token);
            if (!active) return;
            setUser(account.user);
            await syncAccountCart(token, catalog.products);
          } catch {
            if (!active) return;
            localStorage.removeItem("zappy_token");
            setToken(null);
            setUser(null);
            setCart(readGuestCart(catalog.products));
          }
        } else {
          setCart(readGuestCart(catalog.products));
        }
      } catch (error) {
        if (active) setPageError(error.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    initialize();
    return () => { active = false; };
  }, [readGuestCart, syncAccountCart, token]);

  useEffect(() => {
    if (!loading && !user) {
      localStorage.setItem("zappy_cart", JSON.stringify(cart.map(({ id, quantity }) => ({ id, quantity }))));
    }
  }, [cart, loading, user]);

  const visibleProducts = useMemo(() => {
    const search = query.trim().toLowerCase();
    return products.filter((product) => {
      const inCategory = category === "All" || product.category === category;
      const matchesSearch = !search || `${product.name} ${product.description} ${product.category}`.toLowerCase().includes(search);
      return inCategory && matchesSearch;
    });
  }, [products, category, query]);
  const itemCount = cart.reduce((sum, item) => sum + item.quantity, 0);
  const subtotal = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
  const deliveryFee = subtotal === 0 || subtotal >= 35 ? 0 : 2.49;
  const firstName = user?.name?.split(/\s+/)[0] || "Sign in";

  async function addToCart(productId) {
    const product = products.find((item) => item.id === productId);
    if (!product) return;
    try {
      if (user) {
        await api("/api/v1/cart/items", {
          method: "POST", body: JSON.stringify({ product_id: productId, quantity: 1 })
        }, token);
        const result = await api("/api/v1/cart", {}, token);
        setCart(result.items);
      } else {
        setCart((current) => {
          const existing = current.find((item) => item.id === productId);
          return existing
            ? current.map((item) => item.id === productId ? { ...item, quantity: Math.min(99, item.quantity + 1) } : item)
            : [...current, { ...product, quantity: 1 }];
        });
      }
      notify(`${product.name} added to your basket`);
    } catch (error) {
      notify(error.message);
    }
  }

  async function changeQuantity(productId, delta) {
    const item = cart.find((entry) => entry.id === productId);
    if (!item) return;
    const next = item.quantity + delta;
    try {
      if (user) {
        if (next <= 0) {
          await api(`/api/v1/cart/items/${encodeURIComponent(productId)}`, { method: "DELETE" }, token);
        } else {
          await api(`/api/v1/cart/items/${encodeURIComponent(productId)}`, {
            method: "PATCH", body: JSON.stringify({ quantity: next })
          }, token);
        }
        const result = await api("/api/v1/cart", {}, token);
        setCart(result.items);
      } else if (next <= 0) {
        setCart((current) => current.filter((entry) => entry.id !== productId));
      } else {
        setCart((current) => current.map((entry) => entry.id === productId ? { ...entry, quantity: next } : entry));
      }
    } catch (error) {
      notify(error.message);
    }
  }

  function openAuth() {
    setAuthMode("login");
    setAuthError("");
    setModal("auth");
  }

  async function submitAuth(credentials) {
    setAuthBusy(true);
    setAuthError("");
    try {
      const endpoint = authMode === "register" ? "/api/v1/auth/register" : "/api/v1/auth/login";
      const result = await api(endpoint, { method: "POST", body: JSON.stringify(credentials) });
      localStorage.setItem("zappy_token", result.token);
      localStorage.removeItem("zappy_cart");
      setToken(result.token);
      setUser(result.user);
      await syncAccountCart(result.token, products);
      setModal(null);
      notify(`Good to see you, ${result.user.name.split(/\s+/)[0]}!`);
    } catch (error) {
      setAuthError(error.message);
    } finally {
      setAuthBusy(false);
    }
  }

  function signOut() {
    localStorage.setItem("zappy_cart", JSON.stringify(cart.map(({ id, quantity }) => ({ id, quantity }))));
    localStorage.removeItem("zappy_token");
    setToken(null);
    setUser(null);
    notify("You've been signed out");
  }

  async function openOrders() {
    if (!user) {
      openAuth();
      return;
    }
    setModal("orders");
    setOrdersLoading(true);
    setOrdersError("");
    try {
      const result = await api("/api/v1/orders", {}, token);
      setOrders(result.orders);
    } catch (error) {
      setOrdersError(error.message);
    } finally {
      setOrdersLoading(false);
    }
  }

  async function checkout() {
    if (!user) {
      openAuth();
      notify("Sign in to finish your order");
      return;
    }
    if (!address.trim()) {
      document.querySelector("#delivery-address")?.focus();
      notify("Add a delivery address to continue");
      return;
    }
    setCheckoutBusy(true);
    try {
      const key = globalThis.crypto?.randomUUID
        ? globalThis.crypto.randomUUID()
        : `zappy-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
      const result = await api("/api/v1/checkout", {
        method: "POST",
        headers: { "Idempotency-Key": key },
        body: JSON.stringify({ address: address.trim() })
      }, token);
      setCart([]);
      localStorage.removeItem("zappy_cart");
      setAddress("");
      setMobileCartOpen(false);
      setSuccessOrder(result.order.id.slice(0, 8));
      setModal("success");
    } catch (error) {
      notify(error.message);
    } finally {
      setCheckoutBusy(false);
    }
  }

  const resetFilters = () => {
    setCategory("All");
    setQuery("");
  };

  return (
    <>
      <div className="topline"><span className="topline-dot" /> Your neighborhood market, delivered in <strong>10 minutes</strong></div>
      <header className="site-header">
        <Brand />
        <button className="delivery-location" type="button" aria-label="Delivery location">
          <span className="location-icon"><Icon name="pin" /></span>
          <span><small>Delivering to</small><strong>Brooklyn, NY <span className="chevron">⌄</span></strong></span>
        </button>
        <div className="header-actions">
          <button className="icon-button orders-button" type="button" aria-label="Your orders" title="Your orders" onClick={openOrders}><Icon name="orders" /></button>
          <button className="account-button" type="button" aria-label="Account and sign in" title={user ? "Sign out" : "Sign in"} onClick={() => user ? signOut() : openAuth()}>
            <Icon name="person" /><span>{firstName}</span>
          </button>
          <button className="mobile-cart-button" type="button" aria-label="Open your cart" onClick={() => setMobileCartOpen((open) => !open)}>
            <Icon name="cart" /><span>{itemCount}</span>
          </button>
        </div>
      </header>

      <main className="page-shell">
        <section className="hero" aria-labelledby="hero-title">
          <div className="hero-copy">
            <div className="eyebrow"><span className="sparkle">✳</span> THE GOOD STUFF, FAST</div>
            <h1 id="hero-title">A little fresh.<br /><span>A lot faster.</span></h1>
            <p>Everyday groceries, picked with care and at your door in about 10 minutes.</p>
            <div className="hero-note"><span className="hero-check">✓</span> Free delivery on your first order over $35</div>
          </div>
          <div className="hero-art" aria-hidden="true">
            <div className="sun-disc" /><span className="hero-fruit fruit-apple">🍎</span>
            <span className="hero-fruit fruit-orange">🍊</span><span className="hero-fruit fruit-avocado">🥑</span>
            <span className="hero-leaf leaf-one">✳</span><span className="hero-leaf leaf-two">✳</span>
            <div className="delivery-tag"><span>⚡</span><strong>10 min</strong><small>to your door</small></div>
          </div>
          <div className="hero-blob" />
        </section>

        <div className="content-layout">
          <section className="storefront" aria-label="Shop groceries">
            <div className="section-heading">
              <div><div className="section-kicker">GOOD FOOD, GOOD MOOD</div><h2>What sounds good?</h2></div>
              <label className="search-box">
                <Icon name="search" />
                <input id="search-input" type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Find your favorite…" autoComplete="off" aria-label="Search groceries" />
                <kbd>/</kbd>
              </label>
            </div>
            <nav className="category-list" aria-label="Product categories">
              {categories.map((item) => <button key={item} className={`category-chip${item === category ? " active" : ""}`} type="button" onClick={() => setCategory(item)}>{item}</button>)}
            </nav>
            <div className="results-line">
              <span>{query.trim() ? `Results for “${query.trim()}”` : category === "All" ? "Fresh picks for you" : category}</span>
              <span className="results-count">{visibleProducts.length} {visibleProducts.length === 1 ? "item" : "items"}</span>
            </div>
            {loading ? <div className="empty-state"><span>🥬</span><h3>Finding the fresh stuff…</h3></div> :
              pageError ? <div className="empty-state"><span>🌱</span><h3>We’re having a little moment</h3><p>{pageError}</p></div> :
                visibleProducts.length ? <div className="product-grid" aria-live="polite">
                  {visibleProducts.map((product) => <ProductCard key={product.id} product={product} quantity={cart.find((item) => item.id === product.id)?.quantity || 0} onAdd={addToCart} />)}
                </div> : <div className="empty-state"><span>🔎</span><h3>No fresh finds here</h3><p>Try another search or browse a different category.</p><button className="text-button" type="button" onClick={resetFilters}>Clear filters</button></div>}
          </section>

          <aside className={`cart-panel${mobileCartOpen ? " mobile-open" : ""}`} aria-label="Your shopping cart">
            <div className="cart-heading">
              <div><h2>Your basket <span className="basket-emoji">🧺</span></h2><p>{itemCount ? `${itemCount} delicious ${itemCount === 1 ? "pick" : "picks"} and counting.` : "A few good things go a long way."}</p></div>
              <span className="cart-count">{itemCount}</span>
            </div>
            <div className="cart-items">{cart.map((item) => <CartItem key={item.id} item={item} onChange={changeQuantity} />)}</div>
            {!itemCount ? <div className="cart-empty"><div className="empty-bag">🛍️</div><strong>Your basket is taking a nap</strong><span>Add something delicious to wake it up.</span></div> :
              <div className="cart-bottom">
                <div className="delivery-progress">
                  <div className="progress-label"><span>{subtotal >= 35 ? "You've unlocked free delivery!" : `You're ${money(35 - subtotal)} away from free delivery`}</span><span>🚲</span></div>
                  <div className="progress-track"><div className="progress-fill" style={{ width: `${Math.min(100, subtotal / 35 * 100)}%` }} /></div>
                </div>
                <label className="address-field"><span>DELIVERY ADDRESS</span><input id="delivery-address" type="text" maxLength={240} placeholder="Enter your street address" value={address} onChange={(event) => setAddress(event.target.value)} /></label>
                <div className="price-row"><span>Subtotal</span><strong>{money(subtotal)}</strong></div>
                <div className="price-row"><span>Delivery</span><strong>{deliveryFee ? money(deliveryFee) : "Free"}</strong></div>
                <div className="price-row total-row"><span>Total</span><strong>{money(subtotal + deliveryFee)}</strong></div>
                <button className="checkout-button" type="button" onClick={checkout} disabled={checkoutBusy}>
                  <span>{checkoutBusy ? "Placing your order…" : "Continue to checkout"}</span><Icon name="arrow" />
                </button>
                <div className="secure-note"><Icon name="lock" /> Safe, secure &amp; contact-free</div>
              </div>}
          </aside>
        </div>
      </main>

      <footer className="site-footer">
        <Brand footer /><span>Good food, right on time. Made for your neighborhood.</span>
        <span className="footer-status"><i /> All systems fresh</span>
      </footer>

      <div className="mobile-cart-bar">
        <button type="button" onClick={() => setMobileCartOpen((open) => !open)}>
          <span>View basket · <b>{itemCount}</b> items</span><strong>{money(subtotal + deliveryFee)}</strong>
        </button>
      </div>

      {modal === "auth" && <AuthModal mode={authMode} setMode={(mode) => { setAuthMode(mode); setAuthError(""); }} onClose={() => setModal(null)} onSubmit={submitAuth} busy={authBusy} error={authError} />}
      {modal === "orders" && <OrdersModal orders={orders} loading={ordersLoading} error={ordersError} onClose={() => setModal(null)} />}
      {modal === "success" && <SuccessModal orderId={successOrder} onClose={() => setModal(null)} />}
      <div className={`toast${toast ? " visible" : ""}`} role="status" aria-live="polite">{toast}</div>
    </>
  );
}
