import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { email, role, logout, isAuthenticated, isAdmin } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  return (
    <header style={styles.nav}>
      <div style={styles.leftSection}>
        <Link to="/" style={styles.brandLink}>
          Nexus Catalog
        </Link>
        <nav style={styles.navLinks}>
          <Link to="/" style={styles.link}>
            Catalog
          </Link>
          {isAdmin && (
            <>
              <Link to="/admin" style={styles.link}>
                Admin
              </Link>
              <Link to="/products/new" style={styles.link}>
                + Add Product
              </Link>
            </>
          )}
        </nav>
      </div>

      <div style={styles.rightSection}>
        {isAuthenticated ? (
          <>
            <span style={isAdmin ? styles.adminBadge : styles.customerBadge}>
              {isAdmin ? "Admin" : role || "Customer"}
            </span>
            <span style={styles.userLabel}>{email}</span>
            <button onClick={handleLogout} style={styles.logoutBtn}>
              Sign Out
            </button>
          </>
        ) : (
          <Link to="/login" style={styles.loginBtn}>
            Sign In
          </Link>
        )}
      </div>
    </header>
  );
}

const styles = {
  nav: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "14px 32px",
    backgroundColor: "#ffffff",
    borderBottom: "1px solid #e5e7eb",
  },
  leftSection: {
    display: "flex",
    alignItems: "center",
    gap: "28px",
  },
  brandLink: {
    fontSize: "20px",
    fontWeight: "700",
    color: "#111827",
    textDecoration: "none",
  },
  navLinks: {
    display: "flex",
    gap: "16px",
  },
  link: {
    fontSize: "14px",
    fontWeight: "500",
    color: "#4b5563",
    textDecoration: "none",
    padding: "6px 10px",
    borderRadius: "6px",
  },
  rightSection: {
    display: "flex",
    alignItems: "center",
    gap: "16px",
  },
  userLabel: {
    fontSize: "13px",
    color: "#6b7280",
    fontWeight: "500",
  },
  adminBadge: {
    fontSize: "11px",
    fontWeight: "700",
    textTransform: "uppercase",
    letterSpacing: "0.04em",
    padding: "3px 8px",
    borderRadius: "999px",
    backgroundColor: "#dbeafe",
    color: "#1d4ed8",
  },
  customerBadge: {
    fontSize: "11px",
    fontWeight: "600",
    textTransform: "capitalize",
    padding: "3px 8px",
    borderRadius: "999px",
    backgroundColor: "#f3f4f6",
    color: "#4b5563",
  },
  logoutBtn: {
    padding: "6px 14px",
    backgroundColor: "#fee2e2",
    color: "#991b1b",
    border: "1px solid #fecaca",
    borderRadius: "6px",
    fontSize: "13px",
    fontWeight: "600",
    cursor: "pointer",
  },
  loginBtn: {
    padding: "6px 16px",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    border: "none",
    borderRadius: "6px",
    fontSize: "13px",
    fontWeight: "600",
    textDecoration: "none",
    cursor: "pointer",
  },
};