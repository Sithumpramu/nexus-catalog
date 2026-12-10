import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import Navbar from "./Navbar";
import {
  apiGetProduct,
  apiGetProductDocument,
  apiCreateProductDocument,
  apiUpdateProductDocument,
} from "../api/client";
import { useAuth } from "../context/AuthContext";

const buildDefaultTemplate = (name) => `# ${name || "Product Name"}

## Overview
Brief summary of what this product does and who it is built for.

## Technical Specifications
* **Dimensions / Weight:** 
* **Connectivity:** 
* **Compatibility:** 

## Warranty & Box Contents
Includes product unit and documentation. Covered by standard manufacturer warranty.
`;

export default function ProductSpecsEditor() {
  const { productId } = useParams();
  const navigate = useNavigate();
  const { token } = useAuth();

  const [product, setProduct] = useState(null);
  const [hasExistingDoc, setHasExistingDoc] = useState(false);
  const [title, setTitle] = useState("");
  const [markdownContent, setMarkdownContent] = useState("");
  const [chunkCount, setChunkCount] = useState(null);
  const [activeTab, setActiveTab] = useState("write");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  useEffect(() => {
    let isMounted = true;

    const loadData = async () => {
      setLoading(true);
      setError("");
      try {
        const [productData, docData] = await Promise.all([
          apiGetProduct(productId),
          apiGetProductDocument(productId),
        ]);
        if (!isMounted) return;

        setProduct(productData);
        if (docData) {
          setHasExistingDoc(true);
          setTitle(docData.title || "");
          setMarkdownContent(docData.markdown_content || "");
          setChunkCount(docData.chunk_count);
        } else {
          setHasExistingDoc(false);
          setTitle(`${productData.name}: Technical Specification`);
          setMarkdownContent("");
          setChunkCount(0);
        }
      } catch (err) {
        if (isMounted) {
          setError(err.message || "Failed to load product specification details.");
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    loadData();
    return () => {
      isMounted = false;
    };
  }, [productId]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSuccessMsg("");

    const trimmedContent = markdownContent.trim();
    if (trimmedContent.length < 10) {
      setError("Specification content must contain at least 10 characters.");
      return;
    }

    setSaving(true);
    try {
      const payload = {
        title: title.trim() || null,
        markdown_content: trimmedContent,
      };

      const savedDoc = hasExistingDoc
        ? await apiUpdateProductDocument(productId, payload, token)
        : await apiCreateProductDocument(productId, payload, token);

      setHasExistingDoc(true);
      setTitle(savedDoc.title);
      setMarkdownContent(savedDoc.markdown_content);
      setChunkCount(savedDoc.chunk_count);
      setSuccessMsg(
        `Specification saved! ${savedDoc.chunk_count} ${
          savedDoc.chunk_count === 1 ? "chunk" : "chunks"
        } indexed into pgvector and immediately live for AI chat.`
      );
    } catch (err) {
      setError(err.message || "Failed to save specification sheet.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={styles.container}>
      <Navbar />

      <main style={styles.mainContent}>
        <section style={styles.card}>
          <div style={styles.topRow}>
            <div style={{ textAlign: "left" }}>
              <h2 style={styles.heading}>
                {product ? `Manage Specs: ${product.name}` : "Manage Product Specifications"}
              </h2>
              <p style={styles.subheading}>
                {product ? `Product #${product.id} · $${Number(product.price).toFixed(2)}` : ""}
                {!loading && (
                  <>
                    {" · "}
                    <span style={hasExistingDoc ? styles.updatePill : styles.createPill}>
                      {hasExistingDoc ? "Mode: Update (PUT)" : "Mode: Create (POST)"}
                    </span>
                    {chunkCount !== null && hasExistingDoc && (
                      <span> · {chunkCount} indexed chunks</span>
                    )}
                  </>
                )}
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/dashboard")}
              style={styles.backBtn}
            >
              ← Back to Inventory
            </button>
          </div>

          {error && <p style={styles.errorBanner}>{error}</p>}
          {successMsg && <p style={styles.successBanner}>{successMsg}</p>}

          {loading ? (
            <p style={styles.loadingText}>Loading product and specification sheet...</p>
          ) : (
            <form onSubmit={handleSubmit} style={styles.form}>
              <div style={styles.fieldGroup}>
                <label htmlFor="spec-title" style={styles.label}>
                  Document Title
                </label>
                <input
                  id="spec-title"
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. AeroKey 75 Wireless Mechanical Keyboard: Technical Specification"
                  style={styles.input}
                  disabled={saving}
                />
              </div>

              <div style={styles.fieldGroup}>
                <div style={styles.editorHeader}>
                  <label htmlFor="spec-markdown" style={styles.label}>
                    Markdown Specification Content
                  </label>
                  <div style={styles.tabGroup}>
                    {!markdownContent.trim() && (
                      <button
                        type="button"
                        onClick={() => setMarkdownContent(buildDefaultTemplate(product?.name))}
                        style={styles.templateBtn}
                        disabled={saving}
                      >
                        Insert Template
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => setActiveTab("write")}
                      style={activeTab === "write" ? styles.activeTab : styles.tabBtn}
                    >
                      Write
                    </button>
                    <button
                      type="button"
                      onClick={() => setActiveTab("preview")}
                      style={activeTab === "preview" ? styles.activeTab : styles.tabBtn}
                    >
                      Preview
                    </button>
                  </div>
                </div>

                {activeTab === "write" ? (
                  <textarea
                    id="spec-markdown"
                    value={markdownContent}
                    onChange={(e) => setMarkdownContent(e.target.value)}
                    placeholder="Use Markdown headings (#, ##) and bullet lists so RAG chunking keeps each section cleanly grouped..."
                    rows={16}
                    style={styles.textarea}
                    disabled={saving}
                    required
                  />
                ) : (
                  <div style={styles.previewBox}>
                    {markdownContent.trim() ? (
                      <div className="spec-markdown">
                        <ReactMarkdown disallowedElements={["img"]}>
                          {markdownContent}
                        </ReactMarkdown>
                      </div>
                    ) : (
                      <p style={styles.emptyPreview}>Nothing to preview yet.</p>
                    )}
                  </div>
                )}
              </div>

              <div style={styles.footerRow}>
                <span style={styles.hintText}>
                  Saving immediately chunks this Markdown and updates Gemini embeddings in PostgreSQL.
                </span>
                <button type="submit" disabled={saving} style={styles.saveBtn}>
                  {saving
                    ? "Saving & Indexing Embeddings..."
                    : hasExistingDoc
                    ? "Update Spec Sheet"
                    : "Save & Index Spec Sheet"}
                </button>
              </div>
            </form>
          )}
        </section>
      </main>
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
    maxWidth: "900px",
    margin: "32px auto",
    padding: "0 20px",
  },
  card: {
    backgroundColor: "#ffffff",
    padding: "28px",
    borderRadius: "10px",
    border: "1px solid #e5e7eb",
    boxShadow: "0 1px 3px rgba(0,0,0,0.05)",
    colorScheme: "light",
  },
  topRow: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: "16px",
    marginBottom: "20px",
    paddingBottom: "16px",
    borderBottom: "1px solid #e5e7eb",
  },
  heading: {
    margin: "0 0 6px 0",
    fontSize: "20px",
    fontWeight: "700",
    color: "#111827",
  },
  subheading: {
    margin: 0,
    fontSize: "13px",
    color: "#6b7280",
  },
  createPill: {
    padding: "2px 8px",
    borderRadius: "999px",
    backgroundColor: "#dcfce7",
    color: "#166534",
    fontWeight: "600",
    fontSize: "11px",
  },
  updatePill: {
    padding: "2px 8px",
    borderRadius: "999px",
    backgroundColor: "#dbeafe",
    color: "#1d4ed8",
    fontWeight: "600",
    fontSize: "11px",
  },
  backBtn: {
    padding: "8px 14px",
    backgroundColor: "#f3f4f6",
    color: "#374151",
    border: "1px solid #d1d5db",
    borderRadius: "6px",
    fontSize: "13px",
    fontWeight: "600",
    cursor: "pointer",
    flexShrink: 0,
  },
  errorBanner: {
    padding: "10px 14px",
    backgroundColor: "#fee2e2",
    color: "#991b1b",
    borderRadius: "6px",
    fontSize: "13px",
    marginBottom: "16px",
    textAlign: "left",
  },
  successBanner: {
    padding: "10px 14px",
    backgroundColor: "#dcfce7",
    color: "#166534",
    borderRadius: "6px",
    fontSize: "13px",
    marginBottom: "16px",
    textAlign: "left",
  },
  loadingText: {
    textAlign: "center",
    color: "#6b7280",
    padding: "32px 0",
    fontSize: "14px",
  },
  form: {
    display: "flex",
    flexDirection: "column",
    gap: "18px",
    textAlign: "left",
  },
  fieldGroup: {
    display: "flex",
    flexDirection: "column",
    gap: "6px",
  },
  label: {
    fontSize: "13px",
    fontWeight: "600",
    color: "#374151",
  },
  input: {
    width: "100%",
    padding: "10px 12px",
    borderRadius: "6px",
    border: "1px solid #d1d5db",
    fontSize: "14px",
    boxSizing: "border-box",
    backgroundColor: "#ffffff",
    color: "#111827",
  },
  editorHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: "12px",
  },
  tabGroup: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },
  templateBtn: {
    padding: "5px 10px",
    borderRadius: "6px",
    border: "1px solid #bfdbfe",
    backgroundColor: "#eff6ff",
    color: "#1d4ed8",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
    marginRight: "6px",
  },
  tabBtn: {
    padding: "5px 12px",
    borderRadius: "6px",
    border: "1px solid #d1d5db",
    backgroundColor: "#ffffff",
    color: "#4b5563",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
  },
  activeTab: {
    padding: "5px 12px",
    borderRadius: "6px",
    border: "1px solid #2563eb",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
  },
  textarea: {
    width: "100%",
    padding: "12px",
    borderRadius: "6px",
    border: "1px solid #d1d5db",
    fontSize: "13px",
    fontFamily: "ui-monospace, Consolas, monospace",
    lineHeight: "1.55",
    boxSizing: "border-box",
    resize: "vertical",
    backgroundColor: "#ffffff",
    color: "#111827",
  },
  previewBox: {
    minHeight: "320px",
    padding: "16px 20px",
    borderRadius: "6px",
    border: "1px solid #d1d5db",
    backgroundColor: "#f9fafb",
  },
  emptyPreview: {
    color: "#9ca3af",
    fontSize: "13px",
    margin: 0,
  },
  footerRow: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: "12px",
    paddingTop: "8px",
  },
  hintText: {
    fontSize: "12px",
    color: "#6b7280",
  },
  saveBtn: {
    padding: "10px 18px",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    border: "none",
    borderRadius: "6px",
    fontSize: "14px",
    fontWeight: "600",
    cursor: "pointer",
    flexShrink: 0,
  },
};
