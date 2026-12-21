import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { apiGetProducts, apiDeleteProduct} from "../api/client";
import Navbar from "./Navbar";
import EditProduct from "./EditProductModel";
import SpecSheetModal from "./SpecSheetModal";
import UserManagement from "./UserManagement";
import {useAuth} from "../context/AuthContext";
import {useNavigate} from "react-router-dom";
import ChatWidget from "./ChatWidget";

export default function Dashboard() {
  const { token, isAdmin } = useAuth();
  const navigate = useNavigate();
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [deletingId, setDeletingId] = useState(null);
  const [editingProduct, setEditingProduct] = useState(null);
  const [viewingSpecProduct, setViewingSpecProduct] = useState(null);
  const [activeTab, setActiveTab] = useState("inventory");

  const loadProducts = async () => {
    try {
      setLoading(true);
      setError("");
      const data = await apiGetProducts();
      setProducts(data);
    } catch (err) {
      setError(err.message || "Failed to fetch products");
    } finally {
      setLoading(false);
    }
  };

  // First load: `loading` already starts as true, so only set state after the request returns.
  useEffect(() => {
    let cancelled = false;
    apiGetProducts()
      .then((data) => {
        if (!cancelled) setProducts(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || "Failed to fetch products");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const handleAddProductClick = () => {
    if (!isAdmin) return;
    navigate("/products/new");
  };

const handleDelete = async (id) => {
    const confirmed = window.confirm("Are you sure you want to delete this product?");
    if (!confirmed) return;

    setDeletingId(id);
    setError("");

    try {
      await apiDeleteProduct(id, token);
      // Remove product from local state immediately
      setProducts((prev) => prev.filter((item) => item.id !== id));
    } catch (err) {
      setError(err.message || "Could not delete product");
    } finally {
      setDeletingId(null);
    }
  };

  const handleProductUpdated = (updatedItem) => {
    setProducts((prev) =>
      prev.map((item) => (item.id === updatedItem.id ? updatedItem : item))
    );
  };

  return (
    <div style={styles.container}>
      <Navbar />

      <main style={styles.mainContent}>
        <div style={styles.tabBar}>
          <button
            type="button"
            onClick={() => setActiveTab("inventory")}
            style={activeTab === "inventory" ? styles.activeTabBtn : styles.tabBtn}
          >
            Inventory
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("users")}
            style={activeTab === "users" ? styles.activeTabBtn : styles.tabBtn}
          >
            Manage Users
          </button>
        </div>

        {activeTab === "users" ? (
          <UserManagement />
        ) : (
        <section style={styles.card}>
          <div style={styles.headerRow}>
            <div>
              <h2 style={styles.cardTitle}>Inventory List</h2>
            </div>
            <div style={styles.actionGroup}>
              <button onClick={loadProducts} style={styles.refreshBtn}>
                Refresh
              </button>
              {isAdmin && (
                <button onClick={handleAddProductClick} style={styles.addBtn}>
                  + Add Product
                </button>
              )}
            </div>
          </div>

          {error && <p style={styles.errorBanner}>{error}</p>}

          {loading ? (
            <p style={styles.emptyText}>Loading items from database...</p>
          ) : products.length === 0 ? (
            <div style={styles.emptyBox}>
              <p style={styles.emptyText}>No items found in catalog.</p>
              {isAdmin && (
                <Link to="/products/new" style={styles.addBtn}>
                  Add Your First Product
                </Link>
              )}
            </div>
          ) : (
            <table style={styles.table}>
              <thead>
                <tr>
                  <th style={styles.th}>ID</th>
                  <th style={styles.th}>Name</th>
                  <th style={styles.th}>Price</th>
                  <th style={styles.th}>Quantity</th>
                  {isAdmin && (
                    <th style={{ ...styles.th, textAlign: "center", paddingRight: "0px" }}>Actions</th>
                  )}
                </tr>
              </thead>
              <tbody>
                {products.map((item) => (
                  <tr key={item.id} style={styles.tr}>
                    <td style={styles.td}>#{item.id}</td>
                    <td style={{ ...styles.td, fontWeight: "600" }}>
                      <button
                        type="button"
                        onClick={() => setViewingSpecProduct(item)}
                        style={styles.productNameBtn}
                        title="Click to view technical specifications"
                      >
                        {item.name}
                      </button>
                    </td>
                    <td style={styles.td}>${Number(item.price).toFixed(2)}</td>
                    <td style={styles.td}>{item.quantity}</td>
                    {isAdmin && (
                      <td style={{ ...styles.td, textAlign: "center" }}>
                        <button
                          onClick={() => navigate(`/admin/products/${item.id}/specs`)}
                          style={styles.specsBtn}
                        >
                          Specs
                        </button>
                        <button
                          onClick={() => setEditingProduct(item)}
                          style={styles.editBtn}
                        >
                          Edit
                        </button>
                        <button
                          onClick={() => handleDelete(item.id)}
                          disabled={deletingId === item.id}
                          style={styles.deleteBtn}
                        >
                          {deletingId === item.id ? "Deleting..." : "Delete"}
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
        )}
      </main>

      {editingProduct && (
        <EditProduct
          product={editingProduct}
          token={token}
          onClose={() => setEditingProduct(null)}
          onUpdated={handleProductUpdated}
        />
      )}
      {viewingSpecProduct && (
        <SpecSheetModal
          productId={viewingSpecProduct.id}
          productName={viewingSpecProduct.name}
          onClose={() => setViewingSpecProduct(null)}
        />
      )}
      <ChatWidget></ChatWidget>
    </div>
  );
}

const styles = {
  container: {
    minHeight: "100vh",
    backgroundColor: "#f4f6f8",
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
    color: "#1f2937",
  },
  mainContent: {
    maxWidth: "1000px",
    margin: "32px auto",
    padding: "0 20px",
  },
  tabBar: {
    display: "flex",
    gap: "8px",
    marginBottom: "16px",
  },
  tabBtn: {
    padding: "8px 16px",
    backgroundColor: "#ffffff",
    color: "#4b5563",
    border: "1px solid #d1d5db",
    borderRadius: "8px",
    fontSize: "13px",
    fontWeight: "600",
    cursor: "pointer",
  },
  activeTabBtn: {
    padding: "8px 16px",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    border: "1px solid #2563eb",
    borderRadius: "8px",
    fontSize: "13px",
    fontWeight: "600",
    cursor: "pointer",
  },
  card: {
    backgroundColor: "#ffffff",
    padding: "28px",
    borderRadius: "10px",
    border: "1px solid #e5e7eb",
    boxShadow: "0 1px 3px rgba(0,0,0,0.05)",
  },
  headerRow: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: "20px",
  },
  cardTitle: {
    fontSize: "20px",
    fontWeight: "700",
    margin: "0 0 4px 0",
    color: "#111827",
  },
  subtitle: {
    margin: 0,
    fontSize: "13px",
    color: "#6b7280",
  },
  actionGroup: {
    display: "flex",
    gap: "10px",
    alignItems: "center",
  },
  refreshBtn: {
    padding: "9px 14px",
    backgroundColor: "#81a3e8",
    border: "1px solid #d1d5db",
    borderRadius: "6px",
    fontSize: "13px",
    fontWeight: "500",
    cursor: "pointer",
  },
  addBtn: {
    padding: "8px 16px",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    borderRadius: "6px",
    fontSize: "13px",
    fontWeight: "600",
    textDecoration: "none",
  },
  errorBanner: {
    padding: "10px 14px",
    backgroundColor: "#fee2e2",
    color: "#991b1b",
    borderRadius: "6px",
    fontSize: "14px",
    marginBottom: "16px",
  },
  table: {
    width: "100%",
    borderCollapse: "collapse",
    textAlign: "left",
  },
  th: {
    padding: "12px 14px",
    borderBottom: "2px solid #e5e7eb",
    fontSize: "13px",
    fontWeight: "600",
    color: "#4b5563",
    backgroundColor: "#f9fafb",
  },
  tr: {
    borderBottom: "1px solid #f3f4f6",
  },
  td: {
    padding: "14px",
    fontSize: "14px",
  },
  productNameBtn: {
    background: "none",
    border: "none",
    padding: 0,
    font: "inherit",
    fontWeight: "600",
    color: "#1d4ed8",
    cursor: "pointer",
    textDecoration: "underline",
    textUnderlineOffset: "3px",
    textAlign: "left",
  },
  specsBtn: {
    padding: "6px 12px",
    backgroundColor: "#f0fdf4",
    color: "#15803d",
    border: "1px solid #bbf7d0",
    borderRadius: "4px",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
    marginRight: "8px",
  },
  deleteBtn: {
    padding: "6px 12px",
    backgroundColor: "#fff1f2",
    color: "#e11d48",
    border: "1px solid #fecdd3",
    borderRadius: "4px",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
  },
  editBtn: {
    padding: "6px 12px",
    backgroundColor: "#eff6ff",
    color: "#1d4ed8",
    border: "1px solid #bfdbfe",
    borderRadius: "4px",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
    marginRight: "8px",
  },
  emptyBox: {
    textAlign: "center",
    padding: "40px 0",
  },
  emptyText: {
    textAlign: "center",
    color: "#6b7280",
    margin: "0 0 16px 0",
    fontSize: "14px",
  },
};