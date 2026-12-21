import { useState } from "react";
import { apilogin, apiSignup, apiGoogleAuth } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { GoogleLogin } from "@react-oauth/google";
import { useNavigate } from "react-router-dom";

export default function Form() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [isLogin, setLogin] = useState(true);
  const [email, setemail] = useState("");
  const [password, setpassword] = useState("");

  const [isloading, setloading] = useState(false);
  const [statusMsg, setstatusMsg] = useState({ text: "", isError: false });

  const handlesubmit = async (e) => {
    e.preventDefault();

    setstatusMsg({ text: "", isError: false });
    setloading(true);

    try {
      if (isLogin) {
        const data = await apilogin(email, password);
        setstatusMsg({ text: "Login successful!", isError: false });
        login(data.access_token, data.email || email, data.role);
        navigate(data.role === "admin" ? "/admin" : "/");
      } else {
        await apiSignup(email, password);
        setstatusMsg({ text: "Signup successful! Please login", isError: false });

        setLogin(true);
        setpassword("");
      }
    } catch (err) {
      setstatusMsg({ text: err.message, isError: true });
    } finally {
      setloading(false);
    }
  };

  const handleGoogleSuccess = async (credentialResponse) => {
    setstatusMsg({ text: "", isError: false });
    setloading(true);

    try {
      const data = await apiGoogleAuth(credentialResponse.credential);//credentialResponse.credential contains the Google ID token
      login(data.access_token, data.email, data.role);
      navigate(data.role === "admin" ? "/admin" : "/");
    } catch (err) {
      setstatusMsg({ text: err.message || "Failed to authenticate with Google", isError: true });
    } finally {
      setloading(false);
    }
  };

  const handleGoogleError = () => {
    setstatusMsg({ text: "Google sign-in popup was closed or encountered an error", isError: true });
  };

  return (
    <div
      style={{
        maxWidth: "420px",
        margin: "40px auto",
        padding: "30px",
        border: "1px solid #e5e7eb",
        borderRadius: "8px",
        backgroundColor: "#ffffff",
        boxShadow: "0 4px 6px rgba(0, 0, 0, 0.05)",
      }}
    >
      <h1 style={{ fontSize: "22px", marginBottom: "8px" }}>Nexus Catalog</h1>
      <h2 style={{ fontSize: "16px", color: "#6b7280", marginBottom: "16px" }}>
        {isLogin ? "Sign In to your account" : "Create a new account"}
      </h2>

      {statusMsg.text && (
        <p
          style={{
            padding: "8px 12px",
            borderRadius: "4px",
            fontSize: "14px",
            backgroundColor: statusMsg.isError ? "#fee2e2" : "#dcfce7",
            color: statusMsg.isError ? "#991b1b" : "#166534",
          }}
        >
          {statusMsg.text}
        </p>
      )}

      <form onSubmit={handlesubmit}>
        <div style={{ marginBottom: "12px" }}>
          <label style={{ display: "block", fontSize: "14px", marginBottom: "4px" }}>
            Email
          </label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setemail(e.target.value)}
            style={{
              width: "100%",
              padding: "8px",
              boxSizing: "border-box",
              borderRadius: "4px",
              border: "1px solid #d1d5db",
            }}
          />
        </div>

        <div style={{ marginBottom: "16px" }}>
          <label style={{ display: "block", fontSize: "14px", marginBottom: "4px" }}>
            Password
          </label>
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setpassword(e.target.value)}
            style={{
              width: "100%",
              padding: "8px",
              boxSizing: "border-box",
              borderRadius: "4px",
              border: "1px solid #d1d5db",
            }}
          />
        </div>

        <div>
          <button
            type="submit"
            disabled={isloading}
            style={{
              width: "100%",
              padding: "10px",
              marginTop: "8px",
              color: "#ffffff",
              background: "#2563eb",
              border: "none",
              borderRadius: "4px",
              fontWeight: "600",
              cursor: isloading ? "not-allowed" : "pointer",
            }}
          >
            {isloading ? "Processing..." : isLogin ? "Login" : "Signup"}
          </button>
        </div>
      </form>

      <div style={{ margin: "20px 0", textAlign: "center" }}>
        <GoogleLogin
          onSuccess={handleGoogleSuccess}
          onError={handleGoogleError}
        />
      </div>

      <div style={{ marginTop: "16px", textAlign: "center", fontSize: "14px" }}>
        <p style={{ margin: "0 0 6px 0", color: "#4b5563" }}>
          {isLogin ? "Don't have an account?" : "Already have an account?"}
        </p>
        <button
          type="button"
          onClick={() => {
            setLogin(!isLogin);
            setstatusMsg({ text: "", isError: false });
          }}
          style={{
            background: "transparent",
            border: "none",
            color: "#2563eb",
            cursor: "pointer",
            fontWeight: "600",
            textDecoration: "underline",
          }}
        >
          {isLogin ? "Create an account" : "Back to login"}
        </button>
      </div>
    </div>
  );
}