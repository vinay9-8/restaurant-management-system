import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { api } from "../api/client";
import { remove, clear } from "../store";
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
      if (!window.Razorpay) throw new Error("Test checkout unavailable.");
      const { data } = await api.post("/orders", { customer, items:items.map(({id,quantity})=>({id,quantity})) });
      if (!data.test_mode || !data.key_id.startsWith("rzp_test_")) throw new Error("Test mode required.");
      const options = { key: data.key_id, amount: data.razorpay.amount, currency: data.razorpay.currency, name: "Spice Garden (TEST MODE)", order_id: data.razorpay.id, prefill: {name:customer.name,email:customer.email,contact:customer.phone}, theme: { color: "#c99a3d" },
        handler: async (response) => { try { await api.post("/payments/verify", response); setMessage("Test payment verified. Demo order recorded."); dispatch(clear()); } catch (error) { setMessage(error.response?.data?.error || "Payment verification failed."); } } };
      new window.Razorpay(options).open();
    } catch (error) { setMessage(error.response?.data?.error || error.message || "Checkout failed."); }
    finally { setLoading(false); }
  };
  return (
    <>
      <SiteHeader />
      <main className="container py-5">
        <h1>Test checkout</h1><p>No real payments or food orders are accepted. Use Razorpay test credentials only.</p>
        {message && <div className="alert alert-info">{message}</div>}
        {!items.length ? <p>Your cart is empty.</p> : (
          <form onSubmit={checkout}>
            {items.map((item) => <div className="d-flex justify-content-between border-bottom py-2" key={item.id}><span>{item.name} × {item.quantity}</span><button type="button" className="btn btn-sm btn-outline-danger" onClick={() => dispatch(remove(item.id))}>Remove</button></div>)}
            <h3 className="mt-3">₹{total.toFixed(2)}</h3>
            {["name","email","phone"].map((field) => <input key={field} className="form-control mb-2" placeholder={field} value={customer[field]} onChange={(e) => setCustomer({ ...customer, [field]: e.target.value })} required />)}
            <button className="btn btn-gold" disabled={loading}>{loading ? "Processing…" : "Pay with Razorpay (test)"}</button>
          </form>
        )}
      </main>
    </>
  );
}
