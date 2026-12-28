import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../../api/client";
import SiteHeader from "../../components/SiteHeader";

export default function AdminLogin() {
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const submit = async (event) => {
    event.preventDefault(); setError(""); setLoading(true);
    try {
      const { data } = await api.post("/admin/login", form);
      localStorage.setItem("admin_token", data.token);
      navigate("/admin");
    } catch (requestError) { setError(requestError.response?.data?.error || "Login failed."); }
    finally { setLoading(false); }
  };
  return (
    <>
      <SiteHeader admin />
      <main className="container py-5 auth-width">
        <h1>Admin login</h1>
        {error && <div className="alert alert-danger">{error}</div>}
        <form className="card card-body" onSubmit={submit}>
          <input className="form-control mb-3" type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
          <input className="form-control mb-3" type="password" placeholder="Password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
          <button className="btn btn-gold" disabled={loading}>{loading ? "Signing in…" : "Login"}</button>
        </form>
      </main>
    </>
  );
}
