// tau_eval.js
// TAU-bench inspired mini evaluator for EcoPro

(() => {
  const LS_KEY = 'ecopro_cart';

  function readCart() {
    try {
      return JSON.parse(localStorage.getItem(LS_KEY) || '[]');
    } catch {
      return [];
    }
  }

  function saveCart(items) {
    localStorage.setItem(LS_KEY, JSON.stringify(items));
  }

  function clearCart() {
    localStorage.removeItem(LS_KEY);
  }

  // --------- "Tool" functions ----------
  function addItem(product_id, name, price, image, qty = 1) {
    const cart = readCart();
    const existing = cart.find(i => i.product_id === product_id);

    if (existing) {
      existing.qty += qty;
    } else {
      cart.push({
        id: Date.now(),
        product_id,
        name,
        price,
        image,
        qty,
        created_at: new Date().toISOString()
      });
    }
    saveCart(cart);
  }

  function setQty(product_id, qty) {
    const cart = readCart();
    const item = cart.find(i => i.product_id === product_id);
    if (!item) return;
    if (qty <= 0) {
      removeItem(product_id);
      return;
    }
    item.qty = qty;
    saveCart(cart);
  }

  function removeItem(product_id) {
    const cart = readCart().filter(i => i.product_id !== product_id);
    saveCart(cart);
  }

  function placeOrder() {
    clearCart();
    return "Order placed";
  }

  // --------- Helpers ----------
  function normalizeCart() {
    return readCart()
      .map(i => ({
        product_id: i.product_id,
        qty: Number(i.qty),
        price: Number(i.price)
      }))
      .sort((a, b) => a.product_id.localeCompare(b.product_id));
  }

  function sameCart(actual, expected) {
    return JSON.stringify(actual) === JSON.stringify(expected);
  }

  // --------- Tasks ----------
  const TASKS = [
    {
      name: "Task 1: Add one Palm Whisper Shirt",
      run: () => {
        addItem("pro2", "Palm Whisper Shirt", 50, "pro2.png", 1);
      },
      expectedCart: [
        { product_id: "pro2", qty: 1, price: 50 }
      ],
      expectedOrder: false
    },
    {
      name: "Task 2: Add 2 Palm Whisper + 1 Cherry Mist, then remove Cherry Mist",
      run: () => {
        addItem("pro2", "Palm Whisper Shirt", 50, "pro2.png", 2);
        addItem("pro4", "Cherry Mist Shirt", 90, "pro4.png", 1);
        removeItem("pro4");
      },
      expectedCart: [
        { product_id: "pro2", qty: 2, price: 50 }
      ],
      expectedOrder: false
    },
    {
      name: "Task 3: Add item and place order",
      run: () => {
        addItem("pro1", "Tropical Vibe Shirt", 78, "pro1.png", 1);
        placeOrder();
      },
      expectedCart: [],
      expectedOrder: true
    }
  ];

  function renderResults(results) {
    const el = document.getElementById("tau-results");
    if (!el) return;

    el.innerHTML = results.map(r => `
      <div style="border:1px solid #ddd;padding:10px;margin:10px 0;border-radius:8px;">
        <h4>${r.name}</h4>
        <p><strong>Status:</strong> ${r.pass ? "PASS ✅" : "FAIL ❌"}</p>
        <p><strong>Expected:</strong> ${JSON.stringify(r.expected)}</p>
        <p><strong>Actual:</strong> ${JSON.stringify(r.actual)}</p>
      </div>
    `).join("");
  }

  function runTauEval() {
    const results = [];

    for (const task of TASKS) {
      clearCart();
      task.run();

      const actual = normalizeCart();
      const expected = task.expectedCart;
      const pass = sameCart(actual, expected);

      results.push({
        name: task.name,
        pass,
        actual,
        expected
      });
    }

    renderResults(results);
    console.log("TAU-style evaluation complete:", results);
  }

  document.addEventListener("DOMContentLoaded", () => {
    const btn = document.getElementById("run-tau-eval");
    if (btn) {
      btn.addEventListener("click", runTauEval);
    }
  });
})();