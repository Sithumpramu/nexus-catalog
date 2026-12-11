import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { GoogleOAuthProvider } from "@react-oauth/google";
import Form from "./components/AuthForm";
import Storefront from "./components/Storefront";
import Dashboard from "./components/Dashboard";
import AddProduct from "./components/AddProduct";
import ProductSpecsEditor from "./components/ProductSpecsEditor";
import ProtectedRoute from "./components/ProtectedRoute";

const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;

function AuthRoute() {
  const { isAuthenticated, isAdmin } = useAuth();
  // If already logged in, redirect admins to /admin and customers to /
  if (isAuthenticated) {
    return <Navigate to={isAdmin ? "/admin" : "/"} replace />;
  }
  return <Form />;
}

export default function App() {
  return (
    <GoogleOAuthProvider clientId={googleClientId}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
          {/* Public Storefront */}
            <Route path="/" element={<Storefront />} />

          {/* Auth route */}
            <Route path="/login" element={<AuthRoute />} />
            
          {/* Protected (Admin Only) */}
            <Route
            path="/admin"
            element={
              <ProtectedRoute requireAdmin>
                <Dashboard />
              </ProtectedRoute>
            }
          />
            <Route
            path="/products/new"
            element={
              <ProtectedRoute requireAdmin>
                <AddProduct />
              </ProtectedRoute>
            }
          />
            <Route
            path="/admin/products/:productId/specs"
            element={
              <ProtectedRoute requireAdmin>
                <ProductSpecsEditor />
              </ProtectedRoute>
            }
          />

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  </GoogleOAuthProvider>  
  );
}