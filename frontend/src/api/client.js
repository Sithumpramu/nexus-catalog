const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function apilogin(email, password) {
  const response = await fetch(`${BASE_URL}/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, password }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Login failed");
  }

  return await response.json();
}

export async function apiSignup(email, password) {
  const response = await fetch(`${BASE_URL}/auth/signup`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, password }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Signup failed");
  }

  return await response.json();
}



// Public: Get catalog items
export async function apiGetProducts() {
  const response = await fetch(`${BASE_URL}/products/`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to load products");
  }
  return await response.json();
}

// Protected: Requires JWT token in Authorization header
export async function apiCreateProduct(productData, token) {
  const response = await fetch(`${BASE_URL}/products/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(productData),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to create product");
  }
  return await response.json();
}

export async function apiDeleteProduct(productId, token){
  const response = await fetch(`${BASE_URL}/products/${productId}`,{
    method: "DELETE",
    headers:{
      "authorization": `Bearer ${token}`,
    },
  });

  if(!response.ok){
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to delete product");
  }

  return true;
}

// Protected: Update product by ID
export async function apiUpdateProduct(productId, productData, token) {
  const response = await fetch(`${BASE_URL}/products/${productId}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(productData),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to update product");
  }

  return await response.json();
}

export async function apiGoogleAuth(credential) {
  const response = await fetch(`${BASE_URL}/auth/google`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ credential }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Google authentication failed");
  }

  return await response.json();
}

export async function apiSendChatMessage(message, history) {
  const response = await fetch(`${BASE_URL}/chat/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ message, history }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to get response from AI assistant");
  }

  return response.json();
}

// Public: Fetch a single product by ID
export async function apiGetProduct(productId) {
  const response = await fetch(`${BASE_URL}/products/${productId}`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to load product");
  }
  return await response.json();
}

// Public: Fetch a product's Markdown specification sheet (returns null on 404)
export async function apiGetProductDocument(productId) {
  const response = await fetch(`${BASE_URL}/products/${productId}/document`);
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to load specification document");
  }
  return await response.json();
}

// Admin: Create initial specification sheet and trigger RAG chunking/embedding
export async function apiCreateProductDocument(productId, docData, token) {
  const response = await fetch(`${BASE_URL}/products/${productId}/document`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(docData),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to create specification document");
  }
  return await response.json();
}

// Admin: Update existing specification sheet and regenerate RAG embeddings
export async function apiUpdateProductDocument(productId, docData, token) {
  const response = await fetch(`${BASE_URL}/products/${productId}/document`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(docData),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to update specification document");
  }
  return await response.json();
}

// Admin: List all registered users
export async function apiGetUsers(token) {
  const response = await fetch(`${BASE_URL}/users/`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to load users");
  }
  return await response.json();
}

// Admin: Promote or demote a user's role ("admin" | "customer")
export async function apiUpdateUserRole(userId, role, token) {
  const response = await fetch(`${BASE_URL}/users/${userId}/role`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ role }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to update user role");
  }
  return await response.json();
}