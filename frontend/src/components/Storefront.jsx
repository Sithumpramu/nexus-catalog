import { useEffect, useState } from "react";
import { apiGetProducts } from "../api/client";
import Navbar from "./Navbar";
import SpecSheetModal from "./SpecSheetModal";
import ChatWidget from "./ChatWidget";

export default function Storefront() {
  const [products, setProducts] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [viewingSpecProduct, setViewingSpecProduct] = useState(null);

  // `loading` already starts as true, so only set state after the request returns.
  useEffect(() => {
    let cancelled = false;
    apiGetProducts()
      .then((data) => {
        if (!cancelled) setProducts(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || "Failed to load catalog products.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const filteredProducts = products.filter((item) =>
    item.name.toLowerCase().includes(searchQuery.trim().toLowerCase())
  );

  return (
    <div style={styles.container}>
      <Navbar />

      <main style={styles.mainContent}>
        <section style={styles.hero}>
          <div style={styles.heroText}>
            <h1 style={styles.heroTitle}>Nexus Catalog</h1>
            <p style={styles.heroSubtitle}>
              Explore our curated hardware catalog, inspect full technical specifications, or ask
              the Nexus AI Assistant to compare products.
            </p>
          </div>
          <div style={styles.searchRow}>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search products by name..."
              style={styles.searchInput}
              aria-label="Search products"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery("")}
                style={styles.clearBtn}
              >
                Clear
              </button>
            )}
          </div>
        </section>

        {error && <p style={styles.errorBanner}>{error}</p>}

        {loading ? (
          <p style={styles.statusText}>Loading catalog...</p>
        ) : filteredProducts.length === 0 ? (
          <div style={styles.emptyBox}>
            <p style={styles.statusText}>
              {searchQuery
                ? `No products matching "${searchQuery}".`
                : "No products available in the catalog yet."}
            </p>
          </div>
        ) : (
          <section style={styles.grid}>
            {filteredProducts.map((item) => {
              const inStock = Number(item.quantity) > 0;
              return (
                <article key={item.id} style={styles.card}>
                  <div style={styles.cardTop}>
                    <span style={inStock ? styles.inStockBadge : styles.outOfStockBadge}>
                      {inStock ? `in stock` : "Out of stock"}
                    </span>
                    
                  </div>

                  <h2 style={styles.productTitle}>{item.name}</h2>

                  <div style={styles.cardFooter}>
                    <span style={styles.price}>${Number(item.price).toFixed(2)}</span>
                    <button
                      type="button"
                      onClick={() => setViewingSpecProduct(item)}
                      style={styles.specsBtn}
                    >
                      View Specs
                    </button>
                  </div>
                </article>
              );
            })}
          </section>
        )}
      </main>

      {viewingSpecProduct && (
        <SpecSheetModal
          productId={viewingSpecProduct.id}
          productName={viewingSpecProduct.name}
          onClose={() => setViewingSpecProduct(null)}
        />
      )}

      <ChatWidget />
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
    maxWidth: "1040px",
    margin: "0 auto",
    padding: "32px 20px 80px",
  },
  hero: {
    backgroundColor: "#ffffff",
    borderRadius: "12px",
    border: "1px solid #e5e7eb",
    padding: "28px 32px",
    marginBottom: "28px",
    textAlign: "left",
    boxShadow: "0 1px 3px rgba(0,0,0,0.04)",
  },
  heroText: {
    marginBottom: "18px",
  },
  heroTitle: {
    margin: "0 0 8px 0",
    fontSize: "26px",
    fontWeight: "700",
    color: "#111827",
    letterSpacing: "-0.02em",
  },
  heroSubtitle: {
    margin: 0,
    fontSize: "14px",
    color: "#6b7280",
    lineHeight: "1.55",
  },
  searchRow: {
    display: "flex",
    gap: "10px",
    alignItems: "center",
    maxWidth: "460px",
  },
  searchInput: {
    flex: 1,
    padding: "10px 14px",
    borderRadius: "8px",
    border: "1px solid #d1d5db",
    fontSize: "14px",
    backgroundColor: "#ffffff",
    color: "#111827",
    outline: "none",
  },
  clearBtn: {
    padding: "9px 14px",
    borderRadius: "8px",
    border: "1px solid #d1d5db",
    backgroundColor: "#f9fafb",
    color: "#374151",
    fontSize: "13px",
    fontWeight: "600",
    cursor: "pointer",
  },
  errorBanner: {
    padding: "12px 16px",
    backgroundColor: "#fee2e2",
    color: "#991b1b",
    borderRadius: "8px",
    fontSize: "14px",
    marginBottom: "20px",
    textAlign: "left",
  },
  statusText: {
    textAlign: "center",
    color: "#6b7280",
    fontSize: "15px",
    padding: "32px 0",
  },
  emptyBox: {
    backgroundColor: "#ffffff",
    borderRadius: "10px",
    border: "1px solid #e5e7eb",
    padding: "24px",
  },
  grid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))",
    gap: "20px",
    textAlign: "left",
  },
  card: {
    backgroundColor: "#ffffff",
    borderRadius: "12px",
    border: "1px solid #e5e7eb",
    padding: "20px",
    display: "flex",
    flexDirection: "column",
    justifyContent: "space-between",
    gap: "16px",
    boxShadow: "0 1px 3px rgba(0,0,0,0.05)",
  },
  cardTop: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
  },
  inStockBadge: {
    fontSize: "11px",
    fontWeight: "600",
    padding: "3px 9px",
    borderRadius: "999px",
    backgroundColor: "#dcfce7",
    color: "#166534",
  },
  outOfStockBadge: {
    fontSize: "11px",
    fontWeight: "600",
    padding: "3px 9px",
    borderRadius: "999px",
    backgroundColor: "#fee2e2",
    color: "#991b1b",
  },
  idTag: {
    fontSize: "12px",
    color: "#9ca3af",
    fontWeight: "500",
  },
  productTitle: {
    margin: 0,
    fontSize: "17px",
    fontWeight: "700",
    color: "#111827",
    lineHeight: "1.35",
  },
  cardFooter: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    paddingTop: "12px",
    borderTop: "1px solid #f3f4f6",
  },
  price: {
    fontSize: "18px",
    fontWeight: "700",
    color: "#111827",
  },
  specsBtn: {
    padding: "7px 14px",
    backgroundColor: "#eff6ff",
    color: "#1d4ed8",
    border: "1px solid #bfdbfe",
    borderRadius: "7px",
    fontSize: "13px",
    fontWeight: "600",
    cursor: "pointer",
  },
};
