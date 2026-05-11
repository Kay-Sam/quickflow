const API_URL = "http://127.0.0.1:5000";

/* =========================
   AUTH GUARD (RUN ON ADMIN PAGES ONLY)
========================= */
function requireAdmin() {
  const token = localStorage.getItem("admin_token");

  const path = window.location.pathname;

  // don't run guard on login page
  if (path.includes("/admin/login")) return;

  if (!token) {
    window.location.href = "/admin/login";
  }
}
/* =========================
   GLOBAL PARAMS
========================= */
const params = new URLSearchParams(window.location.search);
const editId = params.get("id");

/* =========================
   INIT APP
========================= */
document.addEventListener("DOMContentLoaded", () => {
  requireAdmin();

  loadProducts();
  setupSearch();
  setupImagePreview();
  loadDashboard();

  setupPageMode();
});

/* =========================
   PAGE MODE (ADD / EDIT)
========================= */
function setupPageMode() {
  const title = document.getElementById("pageTitle");
  const desc = document.getElementById("pageDesc");
  const btn = document.getElementById("submitBtn");

  if (!title || !desc || !btn) return;

  if (editId) {
    loadProduct(editId);

    btn.innerText = "Update Product";
    title.innerText = "Edit Product";
    desc.innerText = "Update existing product details";
  } else {
    btn.innerText = "Save Product";
    title.innerText = "Add Product";
    desc.innerText = "Create new product listing";
  }
}

/* =========================
   LOAD PRODUCTS
========================= */
async function loadProducts() {
  const list = document.getElementById("productList");
  if (!list) return;

  try {
    const res = await fetch(`${API_URL}/api/products`);
    let products = await res.json(); 

    if (!Array.isArray(products)) {
      list.innerHTML = `<div class="empty-state">Failed to load products</div>`;
      return;
    }

    // =========================
    //  FILTER LOGIC GOES HERE
    // =========================
    const urlParams = new URLSearchParams(window.location.search);
    const filter = urlParams.get("filter");

    if (filter === "featured") {
      products = products.filter((p) => p.featured);
    }

    // =========================
    // RENDER FINAL RESULT
    // =========================
    renderProducts(products);
  } catch (err) {
    console.error(err);
    list.innerHTML = `<div class="empty-state">Server error</div>`;
  }
}

/* =========================
   RENDER PRODUCTS
========================= */
function renderProducts(products) {
  const list = document.getElementById("productList");
  if (!list) return;

  list.innerHTML = products
    .map(
      (product) => `
    <div class="product-card">

      <div class="product-image">
        <img src="${product.image_url || "https://via.placeholder.com/400x300"}" />
        ${
          product.in_stock
            ? `<span class="stock in-stock">In Stock</span>`
            : `<span class="stock out-stock">Out of Stock</span>`
        }
      </div>

      <div class="product-content">

        <div class="product-category">
          ${(product.category || "")
            .replace(/-/g, " ")
            .replace(/\b\w/g, (l) => l.toUpperCase())}
        </div>

        <h3>${product.name}</h3>

        <p class="price">₦${Number(product.price).toLocaleString()}</p>

        <p class="description">
          ${
            product.description
              ? product.description.length > 80
                ? product.description.substring(0, 80) + "..."
                : product.description
              : ""
          }
        </p>

        <div class="product-actions">
          <button class="btn-outline" onclick="editProduct('${product.id}')">Edit</button>
          <button class="btn-danger" onclick="deleteProduct('${product.id}')">Delete</button>
        </div>

      </div>
    </div>
  `,
    )
    .join("");
}

/* =========================
   LOAD SINGLE PRODUCT
========================= */
async function loadProduct(id) {
  try {
    const res = await fetch(`${API_URL}/api/admin/products/${id}`);
    const product = await res.json();

    if (!res.ok) {
      alert("Product not found");
      return;
    }

    setFormValues(product);
  } catch (err) {
    console.error(err);
  }
}

/* =========================
   SET FORM VALUES
========================= */
function setFormValues(product) {
  document.getElementById("name").value = product.name || "";
  document.getElementById("price").value = product.price || "";
  document.getElementById("category").value = product.category || "";
  document.getElementById("description").value = product.description || "";
  document.getElementById("featured").checked = product.featured || false;
  document.getElementById("in_stock").checked = product.in_stock ?? true;

  const preview = document.getElementById("preview");

  if (preview && product.image_url) {
    preview.src = product.image_url;
    preview.style.display = "block";
  }
}

/* =========================
   ADD PRODUCT
========================= */
async function addProduct() {
  const formData = buildFormData();

  const res = await fetch(`${API_URL}/api/admin/products`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${localStorage.getItem("admin_token")}`,
    },
    body: formData,
  });

  const data = await res.json();

  if (!res.ok) {
    alert(data.error || "Failed");
    return;
  }

  alert("Product saved");
  window.location.href = "/admin/products";
}

/* =========================
   UPDATE PRODUCT
========================= */
async function updateProduct() {
  if (!editId) return;

  const formData = buildFormData();

  const res = await fetch(`${API_URL}/api/admin/products/${editId}`, {
    method: "PUT",
    headers: {
      Authorization: `Bearer ${localStorage.getItem("admin_token")}`,
    },
    body: formData,
  });

  const data = await res.json();

  if (!res.ok) {
    alert(data.error || "Update failed");
    return;
  }

  alert("Product updated");
  window.location.href = "/admin/products";
}

/* =========================
   FORM DATA
========================= */
function buildFormData() {
  const formData = new FormData();

  formData.append("name", document.getElementById("name").value);
  formData.append("price", document.getElementById("price").value);
  formData.append("category", document.getElementById("category").value);
  formData.append("description", document.getElementById("description").value);
  formData.append("featured", document.getElementById("featured").checked);
  formData.append("in_stock", document.getElementById("in_stock").checked);

  const imageFile = document.getElementById("image")?.files[0];
  if (imageFile) formData.append("image", imageFile);

  return formData;
}

/* =========================
   IMAGE PREVIEW
========================= */
function setupImagePreview() {
  const input = document.getElementById("image");
  const preview = document.getElementById("preview");

  if (!input || !preview) return;

  input.addEventListener("change", (e) => {
    const file = e.target.files[0];

    if (file) {
      preview.src = URL.createObjectURL(file);
      preview.style.display = "block";
    }
  });
}

/* =========================
   EDIT + DELETE
========================= */
function editProduct(id) {
  window.location.href = `/admin/product-form?id=${id}`;
}

async function deleteProduct(id) {
  const confirmDelete = confirm("Delete this product?");
  if (!confirmDelete) return;

  const res = await fetch(`${API_URL}/api/admin/products/${id}`, {
    method: "DELETE",
    headers: {
      Authorization: `Bearer ${localStorage.getItem("admin_token")}`,
    },
  });

  const data = await res.json();
  alert(data.message);
  loadProducts();
}

/* =========================
   SEARCH
========================= */
function setupSearch() {
  const search = document.getElementById("search");
  if (!search) return;

  search.addEventListener("input", () => {
    const value = search.value.toLowerCase();

    document.querySelectorAll(".product-card").forEach((card) => {
      const text = card.innerText.toLowerCase();
      card.style.display = text.includes(value) ? "block" : "none";
    });
  });
}

/* =========================
   DASHBOARD
========================= */
async function loadDashboard() {
  const totalEl = document.getElementById("total");
  const featuredEl = document.getElementById("featured");

  if (!totalEl || !featuredEl) return;

  const res = await fetch(`${API_URL}/api/products`);
  const products = await res.json();

  totalEl.innerText = products.length;
  featuredEl.innerText = products.filter((p) => p.featured).length;
}
/* =========================
   SUBMIT HANDLER
========================= */
function handleSubmit() {
  if (editId) updateProduct();
  else addProduct();
}

/* =========================
   LOGOUT
========================= */
function logout() {
  localStorage.removeItem("admin_token");
  window.location.replace("/admin/login");
}
window.login = async function () {
  const username = document.getElementById("username").value;
  const password = document.getElementById("password").value;

  const res = await fetch(`${API_URL}/api/admin/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ username, password }),
  });

  const data = await res.json();

  if (!res.ok) {
    alert(data.error || "Login failed");
    return;
  }

  localStorage.setItem("admin_token", data.token);

  window.location.href = "/admin/dashboard";
};

function goToProducts(type) {
  window.location.href = `/admin/products?filter=${type}`;
}
function toggleSidebar() {
  document.querySelector(".sidebar")?.classList.toggle("active");
  document.querySelector(".overlay")?.classList.toggle("active");
}
function togglePassword() {
  const input = document.getElementById("password");
  const icon = document.getElementById("eyeIcon");

  if (input.type === "password") {
    input.type = "text";
    icon.classList.remove("fa-eye-slash");
    icon.classList.add("fa-eye");
  } else {
    input.type = "password";
    icon.classList.remove("fa-eye");
    icon.classList.add("fa-eye-slash");
  }
}