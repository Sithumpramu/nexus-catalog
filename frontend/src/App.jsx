import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { GoogleOAuthProvider } from "@react-oauth/google";
import Form from "./components/AuthForm";
import Dashboard from "./components/Dashboard";
import AddProduct from "./components/AddProduct";
import ProductSpecsEditor from "./components/ProductSpecsEditor";
import ProtectedRoute from "./components/ProtectedRoute";

const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;

function AuthRoute() {
  const { isAuthenticated } = useAuth();
  // If already logged in, redirect straight to dashboard
  return isAuthenticated ? <Navigate to="/dashboard" replace /> : <Form />;
}

export default function App() {
  return (
    <GoogleOAuthProvider clientId={googleClientId}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
          {/* Public */}
            <Route path="/" element={<Dashboard />} />
            <Route path="/dashboard" element = {<Dashboard />} />
         
          {/* Auth route */}
            <Route path="/login" element={<AuthRoute />} />
            
          {/* Protected (Admin Only) */}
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