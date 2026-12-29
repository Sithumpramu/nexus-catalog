import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { apiSendChatMessage } from "../api/client";
import SpecSheetModal from "./SpecSheetModal";

const MIN_SOURCE_SCORE = 0.45;
const MAX_SOURCES = 3;

// Drop weak matches, keep the best chunk per product section, and show the top few
const formatTopSources = (rawSources = []) => {
  const seen = new Map();
  for (const src of rawSources) {
    if (src.hybrid_score < MIN_SOURCE_SCORE) continue;
    const key = `${src.product_id}-${src.section_header || "general"}`;
    const existing = seen.get(key);
    if (!existing || src.hybrid_score > existing.hybrid_score) {
      seen.set(key, src);
    }
  }
  return Array.from(seen.values())
    .sort((a, b) => b.hybrid_score - a.hybrid_score)
    .slice(0, MAX_SOURCES);
};

export default function ChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([
    { role: "model", content: "Hi! Ask me anything about Nexus Catalog." },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [activeSpecProduct, setActiveSpecProduct] = useState(null);

  const handleSend = async (e) => {
    e.preventDefault();
    const trimmed = input.trim();//remove spaces from the input
    if (!trimmed || loading) return;

    const updatedHistory = [...messages, { role: "user", content: trimmed }];
    setMessages(updatedHistory);

    setInput("");// Clear input field
    setLoading(true);

    try {
      // Skip the greeting and send the last 6 turns, which is all the agent uses.
      // Send only role and content; sources are for display
      const historyToSend = messages
        .slice(1)
        .slice(-6)
        .map(({ role, content }) => ({ role, content: content.slice(0, 8000) }));
      const data = await apiSendChatMessage(trimmed, historyToSend);

      setMessages((prev) => [
        ...prev,
        {
          role: "model",
          content: data.reply,
          sources: formatTopSources(data.sources),
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "model", content: `Error: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) {
    return (
      <button onClick={() => setIsOpen(true)} style={styles.floatingBtn}>
        Chat with AI
      </button>
    );
  }

  return (
    <div style={styles.chatBox}>
      <div style={styles.chatHeader}>
        <span style={{ fontWeight: "600" }}>Nexus Assistant</span>
        <button
          onClick={() => setIsOpen(false)}
          style={styles.closeBtn}
          aria-label="Close chat"
        >
          ✕
        </button>
      </div>

      <div style={styles.messageList}>
        {messages.map((msg, index) => (
          <div
            key={index}
            style={msg.role === "user" ? styles.userMsg : styles.botMsg}
          >
            {msg.role === "model" ? (
              <div className="chat-markdown">
                <ReactMarkdown disallowedElements={["img", "a"]} unwrapDisallowed>{msg.content}</ReactMarkdown>
              </div>
            ) : (
              msg.content
            )}
            {msg.role === "model" && msg.sources?.length > 0 && (
              <div style={styles.sources}>
                <span style={styles.sourcesLabel}>Sources</span>
                <div style={styles.sourceList}>
                  {msg.sources.map((src) => (
                    <button
                      type="button"
                      key={`${src.product_id}-${src.section_header || "general"}`}
                      title={`View specs: ${src.product_name}${src.section_header ? ` · ${src.section_header}` : ""}`}
                      onClick={() =>
                        setActiveSpecProduct({
                          id: src.product_id,
                          name: src.product_name,
                        })
                      }
                      style={styles.sourceChip}
                    >
                      <span style={styles.sourceText}>
                        <strong style={{ fontWeight: "600" }}>{src.product_name}</strong>
                        {src.section_header && (
                          <span style={styles.sourceSection}> · {src.section_header}</span>
                        )}
                      </span>
                      <span style={styles.sourceScore}>
                        {Math.round(src.hybrid_score * 100)}%
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}
        {loading && <div style={styles.botMsg}>Thinking...</div>}
      </div>

      <form onSubmit={handleSend} style={styles.inputRow}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question..."
          style={styles.input}
          disabled={loading}
        />
        <button type="submit" disabled={loading || !input.trim()} style={styles.sendBtn}>
          Send
        </button>
      </form>
      {activeSpecProduct && (
        <SpecSheetModal
          productId={activeSpecProduct.id}
          productName={activeSpecProduct.name}
          onClose={() => setActiveSpecProduct(null)}
        />
      )}
    </div>
  );
}

const styles = {
  floatingBtn: {
    position: "fixed",
    bottom: "24px",
    right: "24px",
    padding: "12px 20px",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    border: "none",
    borderRadius: "999px",
    fontSize: "14px",
    fontWeight: "600",
    cursor: "pointer",
    boxShadow: "0 4px 12px rgba(37, 99, 235, 0.3)",
  },
  chatBox: {
    position: "fixed",
    bottom: "24px",
    right: "24px",
    width: "350px",
    height: "460px",
    backgroundColor: "#ffffff",
    borderRadius: "12px",
    border: "1px solid #e5e7eb",
    boxShadow: "0 10px 25px rgba(0, 0, 0, 0.12)",
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
    zIndex: 1000,
    textAlign: "left",
    colorScheme: "light",
  },
  chatHeader: {
    padding: "14px 18px",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    fontSize: "14px",
  },
  closeBtn: {
    background: "none",
    border: "none",
    color: "#ffffff",
    opacity: 0.8,
    padding: "2px 4px",
    fontSize: "14px",
    cursor: "pointer",
  },
  messageList: {
    flex: 1,
    padding: "14px",
    overflowY: "auto",
    display: "flex",
    flexDirection: "column",
    gap: "10px",
    backgroundColor: "#f9fafb",
  },
  userMsg: {
    alignSelf: "flex-end",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    padding: "10px 14px",
    borderRadius: "12px 12px 2px 12px",
    fontSize: "13px",
    maxWidth: "85%",
    lineHeight: "1.5",
    whiteSpace: "pre-wrap",
  },
  botMsg: {
    alignSelf: "flex-start",
    backgroundColor: "#ffffff",
    color: "#1f2937",
    border: "1px solid #e5e7eb",
    padding: "10px 14px",
    borderRadius: "12px 12px 12px 2px",
    fontSize: "13px",
    maxWidth: "85%",
    lineHeight: "1.5",
  },
  sources: {
    marginTop: "8px",
    paddingTop: "8px",
    borderTop: "1px solid #e5e7eb",
  },
  sourcesLabel: {
    display: "block",
    marginBottom: "6px",
    fontSize: "11px",
    fontWeight: "600",
    textTransform: "uppercase",
    letterSpacing: "0.05em",
    color: "#6b7280",
  },
  sourceList: {
    display: "flex",
    flexDirection: "column",
    gap: "4px",
  },
  sourceChip: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: "8px",
    width: "100%",
    textAlign: "left",
    padding: "5px 8px",
    backgroundColor: "#f9fafb",
    border: "1px solid #e5e7eb",
    borderRadius: "8px",
    fontSize: "12px",
    color: "#374151",
    cursor: "pointer",
  },
  sourceText: {
    minWidth: 0,
    overflow: "hidden",
    textOverflow: "ellipsis",
    whiteSpace: "nowrap",
  },
  sourceSection: {
    color: "#6b7280",
  },
  sourceScore: {
    flexShrink: 0,
    padding: "0 5px",
    backgroundColor: "#eff6ff",
    color: "#2563eb",
    borderRadius: "4px",
    fontSize: "10px",
    fontWeight: "600",
  },
  inputRow: {
    display: "flex",
    padding: "10px",
    borderTop: "1px solid #e5e7eb",
    backgroundColor: "#ffffff",
    gap: "8px",
  },
  input: {
    flex: 1,
    padding: "8px 12px",
    border: "1px solid #d1d5db",
    borderRadius: "6px",
    fontSize: "13px",
    outline: "none",
  },
  sendBtn: {
    padding: "8px 14px",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    border: "none",
    borderRadius: "6px",
    fontSize: "13px",
    fontWeight: "600",
    cursor: "pointer",
  },
};