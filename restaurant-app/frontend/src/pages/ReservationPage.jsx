import { useState } from "react";
import { api } from "../api/client";
import SiteHeader from "../components/SiteHeader";

export default function ReservationPage() {
  const [form, setForm] = useState({ name: "", email: "", phone: "", date: "", time_slot: "", guests: 2, requests: "" });
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const submit = async (event) => {
    event.preventDefault(); setLoading(true); setMessage("");
    try { await api.post("/reservations", form); setMessage("Demo reservation request recorded. No real table is booked."); }
    catch (error) { setMessage(error.response?.data?.error || "Reservation failed."); }
    finally { setLoading(false); }
  };
  const change = ({ target }) => setForm({ ...form, [target.name]: target.value });
  return (
    <>
      <SiteHeader />
      <main className="container py-5 auth-width">
        <h1>Make It a Moment</h1><p>Demonstration only: please use fictional contact details.</p>
        {message && <div className="alert alert-info">{message}</div>}
        <form className="card card-body" onSubmit={submit}>
          {["name","email","phone","date"].map((field) => <input key={field} className="form-control mb-3" name={field} type={field === "date" ? "date" : field === "email" ? "email" : "text"} placeholder={field} value={form[field]} onChange={change} required />)}
          <select className="form-select mb-3" name="time_slot" value={form.time_slot} onChange={change} required>
            <option value="">Select time</option>
            {["12:00 PM","1:00 PM","2:00 PM","3:00 PM","4:00 PM","5:00 PM","6:00 PM","7:00 PM","8:00 PM","9:00 PM"].map((time) => <option key={time}>{time}</option>)}
          </select>
          <input className="form-control mb-3" name="guests" type="number" min="1" value={form.guests} onChange={change} required />
          <textarea className="form-control mb-3" name="requests" placeholder="Special requests" value={form.requests} onChange={change} />
          <button className="btn btn-gold" disabled={loading}>{loading ? "Submitting…" : "Request reservation"}</button>
        </form>
      </main>
    </>
  );
}
