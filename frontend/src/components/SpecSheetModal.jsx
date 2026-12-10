import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import { apiGetProductDocument } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function SpecSheetModal({ productId, productName, onClose }) {
  const { isAdmin } = useAuth();
  const navigate = useNavigate();
  const [doc, setDoc] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;

    const loadDoc = async () => {
      setLoading(true);
      setError("");
      try {
        const data = await apiGetProductDocument(productId);
        if (isMounted) {
          setDoc(data);
        }
      } catch (err) {
        if (isMounted) {
          setError(err.message || "Failed to load specification sheet.");
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    loadDoc();

    const handleKeyDown = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);

    return () => {
      isMounted = false;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [productId, onClose]);

  const handleEditSpecs = () => {
    onClose();
    navigate(`/admin/products/${productId}/specs`);
  };

  return (
    <div style={styles.overlay} onClick={onClose} role="dialog" aria-modal="true">
      <div style={styles.modal} onClick={(e) => e.stopPropagation()}>
        <div style={styles.header}>
          <div style={styles.headerText}>
            <h3 style={styles.title}>
              {doc?.title || (productName ? `${productName} — Specifications` : "Product Specifications")}
            </h3>
            {doc && (
              <span style={styles.meta}>
                {doc.chunk_count} indexed {doc.chunk_count === 1 ? "chunk" : "chunks"}
                {doc.updated_at ? ` · Updated ${new Date(doc.updated_at).toLocaleDateString()}` : ""}
              </span>
            )}
          </div>
          <div style={styles.headerActions}>
            {isAdmin && (
              <button type="button" onClick={handleEditSpecs} style={styles.editBtn}>
                {doc ? "Edit Specs" : "+ Add Specs"}
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              style={styles.closeBtn}
              aria-label="Close specification modal"
            >
              ✕
            </button>
          </div>
        </div>

        <div style={styles.body}>
          {loading ? (
            <p style={styles.statusText}>Loading specification sheet...</p>
          ) : error ? (
            <p style={styles.errorBanner}>{error}</p>
          ) : !doc ? (
            <div style={styles.emptyState}>
              <p style={styles.statusText}>
                No technical specification sheet has been added for this product yet.
              </p>
              {isAdmin && (
                <button type="button" onClick={handleEditSpecs} style={styles.primaryBtn}>
                  + Add Specification Sheet
                </button>
              )}
            </div>
          ) : (
            <div className="spec-markdown">
              <ReactMarkdown disallowedElements={["img"]}>{doc.markdown_content}</ReactMarkdown>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

const styles = {
  overlay: {
    position: "fixed",
    inset: 0,
    backgroundColor: "rgba(15, 23, 42, 0.55)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    padding: "20px",
    zIndex: 1100,
  },
  modal: {
    width: "100%",
    maxWidth: "700px",
    maxHeight: "82vh",
    backgroundColor: "#ffffff",
    borderRadius: "12px",
    border: "1px solid #e5e7eb",
    boxShadow: "0 20px 40px rgba(0, 0, 0, 0.2)",
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
    colorScheme: "light",
  },
  header: {
    padding: "16px 20px",
    borderBottom: "1px solid #e5e7eb",
    backgroundColor: "#f8fafc",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: "12px",
    textAlign: "left",
  },
  headerText: {
    minWidth: 0,
  },
  title: {
    margin: 0,
    fontSize: "16px",
    fontWeight: "700",
    color: "#111827",
    lineHeight: "1.35",
  },
  meta: {
    display: "inline-block",
    marginTop: "4px",
    fontSize: "12px",
    color: "#6b7280",
  },
  headerActions: {
    display: "flex",
    alignItems: "center",
    gap: "8px",
    flexShrink: 0,
  },
  editBtn: {
    padding: "6px 12px",
    backgroundColor: "#eff6ff",
    color: "#1d4ed8",
    border: "1px solid #bfdbfe",
    borderRadius: "6px",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
  },
  closeBtn: {
    background: "none",
    border: "1px solid #d1d5db",
    borderRadius: "6px",
    color: "#4b5563",
    padding: "4px 9px",
    fontSize: "14px",
    cursor: "pointer",
  },
  body: {
    padding: "20px 24px",
    overflowY: "auto",
    flex: 1,
    backgroundColor: "#ffffff",
  },
  statusText: {
    textAlign: "center",
    color: "#6b7280",
    fontSize: "14px",
    margin: "16px 0",
  },
  emptyState: {
    textAlign: "center",
    padding: "20px 0",
  },
  primaryBtn: {
    padding: "8px 16px",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    border: "none",
    borderRadius: "6px",
    fontSize: "13px",
    fontWeight: "600",
    cursor: "pointer",
  },
  errorBanner: {
    padding: "10px 14px",
    backgroundColor: "#fee2e2",
    color: "#991b1b",
    borderRadius: "6px",
    fontSize: "13px",
    textAlign: "left",
  },
};
