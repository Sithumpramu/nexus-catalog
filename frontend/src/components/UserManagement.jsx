import { useEffect, useState } from "react";
import { apiGetUsers, apiUpdateUserRole } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function UserManagement() {
  const { token, email: currentEmail } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [updatingId, setUpdatingId] = useState(null);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadUsers = async () => {
    try {
      setLoading(true);
      setError("");
      const data = await apiGetUsers(token);
      setUsers(data);
    } catch (err) {
      setError(err.message || "Failed to load users.");
    } finally {
      setLoading(false);
    }
  };

  // First load: `loading` already starts as true, so only set state after the request returns.
  useEffect(() => {
    let cancelled = false;
    apiGetUsers(token)
      .then((data) => {
        if (!cancelled) setUsers(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || "Failed to load users.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  const handleToggleRole = async (user) => {
    const nextRole = user.role === "admin" ? "customer" : "admin";
    const actionLabel =
      nextRole === "admin"
        ? `promote ${user.email} to Admin`
        : `revoke Admin privileges from ${user.email}`;

    if (!window.confirm(`Are you sure you want to ${actionLabel}?`)) {
      return;
    }

    setUpdatingId(user.id);
    setError("");
    setSuccessMsg("");

    try {
      const updated = await apiUpdateUserRole(user.id, nextRole, token);
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
      setSuccessMsg(`Updated ${updated.email} to "${updated.role}".`);
    } catch (err) {
      setError(err.message || "Failed to update user role.");
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <section style={styles.card}>
      <div style={styles.headerRow}>
        <div style={{ textAlign: "left" }}>
          <h2 style={styles.cardTitle}>Manage Users</h2>
          <p style={styles.subtitle}>
            Promote customers to Admin or revoke Admin privileges. Changes take effect immediately.
          </p>
        </div>
        <button type="button" onClick={loadUsers} style={styles.refreshBtn}>
          Refresh
        </button>
      </div>

      {error && <p style={styles.errorBanner}>{error}</p>}
      {successMsg && <p style={styles.successBanner}>{successMsg}</p>}

      {loading ? (
        <p style={styles.emptyText}>Loading registered users...</p>
      ) : users.length === 0 ? (
        <p style={styles.emptyText}>No registered users found.</p>
      ) : (
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>ID</th>
              <th style={styles.th}>Email</th>
              <th style={styles.th}>Role</th>
              <th style={{ ...styles.th, textAlign: "center" }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => {
              const isSelf =
                currentEmail &&
                user.email.toLowerCase() === currentEmail.toLowerCase();
              const isAdminRole = user.role === "admin";

              return (
                <tr key={user.id} style={styles.tr}>
                  <td style={styles.td}>#{user.id}</td>
                  <td style={{ ...styles.td, fontWeight: "600" }}>
                    {user.email}
                    {isSelf && <span style={styles.youTag}>You</span>}
                  </td>
                  <td style={styles.td}>
                    <span style={isAdminRole ? styles.adminBadge : styles.customerBadge}>
                      {isAdminRole ? "Admin" : "Customer"}
                    </span>
                  </td>
                  <td style={{ ...styles.td, textAlign: "center" }}>
                    {isSelf ? (
                      <span style={styles.selfNote}>Current Admin</span>
                    ) : (
                      <button
                        type="button"
                        onClick={() => handleToggleRole(user)}
                        disabled={updatingId === user.id}
                        style={isAdminRole ? styles.revokeBtn : styles.promoteBtn}
                      >
                        {updatingId === user.id
                          ? "Updating..."
                          : isAdminRole
                          ? "Revoke Admin"
                          : "Make Admin"}
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}

const styles = {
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
    gap: "12px",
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
  refreshBtn: {
    padding: "9px 14px",
    backgroundColor: "#f3f4f6",
    color: "#374151",
    border: "1px solid #d1d5db",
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
  youTag: {
    marginLeft: "8px",
    fontSize: "11px",
    fontWeight: "600",
    padding: "2px 7px",
    borderRadius: "999px",
    backgroundColor: "#f3f4f6",
    color: "#4b5563",
  },
  adminBadge: {
    fontSize: "11px",
    fontWeight: "700",
    textTransform: "uppercase",
    letterSpacing: "0.04em",
    padding: "3px 9px",
    borderRadius: "999px",
    backgroundColor: "#dbeafe",
    color: "#1d4ed8",
  },
  customerBadge: {
    fontSize: "11px",
    fontWeight: "600",
    padding: "3px 9px",
    borderRadius: "999px",
    backgroundColor: "#f3f4f6",
    color: "#4b5563",
  },
  selfNote: {
    fontSize: "12px",
    color: "#9ca3af",
    fontWeight: "500",
  },
  promoteBtn: {
    padding: "6px 12px",
    backgroundColor: "#eff6ff",
    color: "#1d4ed8",
    border: "1px solid #bfdbfe",
    borderRadius: "5px",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
  },
  revokeBtn: {
    padding: "6px 12px",
    backgroundColor: "#fff1f2",
    color: "#e11d48",
    border: "1px solid #fecdd3",
    borderRadius: "5px",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
  },
  emptyText: {
    textAlign: "center",
    color: "#6b7280",
    margin: "24px 0",
    fontSize: "14px",
  },
};
