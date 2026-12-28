import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { api } from "../api/client";
import { remove } from "../store";
import SiteHeader from "../components/SiteHeader";

export default function CartPage() {
  const items = useSelector((state) => state.cart);
  const dispatch = useDispatch();
  const [customer, setCustomer] = useState({ name: "", email: "", phone: "" });
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const total = items.reduce((sum, item) => sum + Number(item.price) * item.quantity, 0);
  const checkout = async (event) => {
    event.preventDefault(); setLoading(true); setMessage("");
    try {
      const { data } = await api.post("/orders", { customer, items });
      const options = { key: data.key_id, amount: data.razorpay.amount, currency: data.razorpay.currency, name: "Spice Garden", order_id: data.razorpay.id, prefill: customer, theme: { color: "#c99a3d" },
        handler: async (response) => { try { await api.post("/payments/verify", response); setMessage("Payment verified. Order placed."); } catch (error) { setMessage(error.response?.data?.error || "Payment verification failed."); } } };
      new window.Razorpay(options).open();
    } catch (error) { setMessage(error.response?.data?.error || "Checkout failed."); }
    finally { setLoading(false); }
  };
  return (
    <>
      <SiteHeader />
      <main className="container py-5">
        <h1>Checkout</h1>
        {message && <div className="alert alert-info">{message}</div>}
        {!items.length ? <p>Your cart is empty.</p> : (
          <form onSubmit={checkout}>
            {items.map((item) => <div className="d-flex justify-content-between border-bottom py-2" key={item.id}><span>{item.name} × {item.quantity}</span><button type="button" className="btn btn-sm btn-outline-danger" onClick={() => dispatch(remove(item.id))}>Remove</button></div>)}
            <h3 className="mt-3">₹{total.toFixed(2)}</h3>
            {["name","email","phone"].map((field) => <input key={field} className="form-control mb-2" placeholder={field} value={customer[field]} onChange={(e) => setCustomer({ ...customer, [field]: e.target.value })} required />)}
            <button className="btn btn-gold" disabled={loading}>{loading ? "Processing…" : "Pay with Razorpay"}</button>
          </form>
        )}
      </main>
    </>
  );
}
