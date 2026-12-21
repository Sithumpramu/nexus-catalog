import { useState, createContext, useContext } from "react";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("token"));
  const [email, setEmail] = useState(() => localStorage.getItem("email"));
  const [role, setRole] = useState(() => localStorage.getItem("role"));

  const login = (newToken, newEmail, newRole = "customer") => {
    const resolvedRole = newRole || "customer";
    setToken(newToken);
    setEmail(newEmail);
    setRole(resolvedRole);
    localStorage.setItem("token", newToken);
    localStorage.setItem("email", newEmail);
    localStorage.setItem("role", resolvedRole);
  };

  const logout = () => {
    setToken(null);
    setEmail(null);
    setRole(null);
    localStorage.removeItem("token");
    localStorage.removeItem("email");
    localStorage.removeItem("role");
  };

  return (
    <AuthContext.Provider
      value={{
        token,
        email,
        role,
        login,
        logout,
        isAuthenticated: !!token,
        isAdmin: !!token && role === "admin",
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// The provider and its hook live together on purpose; only fast refresh in dev is affected.
// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  return useContext(AuthContext);
}