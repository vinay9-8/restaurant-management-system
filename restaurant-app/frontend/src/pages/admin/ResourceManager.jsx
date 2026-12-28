import { useEffect, useState } from "react";
import { api, adminHeaders } from "../../api/client";

const config = {
  orders: { title: "Orders", resource: "orders", statuses: ["New","Preparing","Ready","Delivered","Picked up"] },
  reservations: { title: "Reservations", resource: "reservations", statuses: ["Pending","Confirmed","Cancelled","Completed"] },
  blocked_slots: { title: "Blocked dates & slots", resource: "blocked_slots", editable: true },
  menu: { title: "Menu management", resource: "menu_items", editable: true },
  messages: { title: "Messages", resource: "messages", statuses: ["Unread","Read","Replied"] },
  reviews: { title: "Review moderation", resource: "reviews", statuses: ["Pending","Approved","Hidden"] },
  gallery: { title: "Gallery", resource: "gallery_items", editable: true },
  settings: { title: "Restaurant settings", resource: "restaurant_settings", settings: true },
};

export default function ResourceManager({ module }) {
  const current = config[module];
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");
  const [form, setForm] = useState({});
  const [showForm, setShowForm] = useState(false);
  const load = () => api.get(`/admin/${current.resource}`, { headers: adminHeaders() }).then(({ data }) => setRows(Array.isArray(data) ? data : [])).catch((requestError) => setError(requestError.response?.data?.error || "Unable to load records."));
  useEffect(() => { setError(""); load(); }, [module]);
  const updateStatus = async (row, status) => {
    const suffix = module === "reservations" ? `/${row.id}/status` : module === "messages" ? `/${row.id}/status` : module === "reviews" ? `/${row.id}/status` : "";
    const resource = module === "orders" ? "orders" : module === "reservations" ? "reservations" : module === "messages" ? "messages" : "reviews";
    try {
      await api.request({ url: module === "orders" ? `/admin/orders/${row.id}` : `/admin/${resource}${suffix}`, method: module === "orders" ? "put" : "put", data: module === "orders" ? { status, payment_status: row.payment_status } : { status }, headers: adminHeaders() });
      load();
    } catch (requestError) { setError(requestError.response?.data?.error || "Update failed."); }
  };
  const save = async (event) => {
    event.preventDefault();
    try {
      if (current.settings) await api.put("/admin/settings", form, { headers: adminHeaders() });
      else if (module === "menu") await api.request({ url: form.id ? `/admin/menu_items/${form.id}` : "/admin/menu_items", method: form.id ? "put" : "post", data: form, headers: adminHeaders() });
      else if (module === "gallery") await api.request({ url: form.id ? `/admin/gallery_items/${form.id}` : "/admin/gallery_items", method: form.id ? "put" : "post", data: form, headers: adminHeaders() });
      else if (module === "blocked_slots") await api.post("/admin/blocked_slots", form, { headers: adminHeaders() });
      setShowForm(false); setForm({}); load();
    } catch (requestError) { setError(requestError.response?.data?.error || "Save failed."); }
  };
  const remove = async (row) => {
    if (!window.confirm("Delete this record?")) return;
    try { await api.delete(`/admin/${current.resource}/${row.id}`, { headers: adminHeaders() }); load(); }
    catch (requestError) { setError(requestError.response?.data?.error || "Delete failed."); }
  };
  const fields = module === "menu" ? ["name","description","price","category","image_url","badge"] : module === "gallery" ? ["image_url","caption","sort_order"] : module === "blocked_slots" ? ["blocked_date","time_slot","reason"] : ["name","phone","email","address","opening_hours","map_coordinates","promotion_text"];
  return (
    <div>
      <div className="admin-page-heading">
        <div><p>Management</p><h1>{current.title}</h1></div>
        {(current.editable || current.settings) && <button className="btn btn-gold" onClick={() => { setForm(current.settings && rows[0] ? rows[0] : {}); setShowForm(true); }}>{current.settings ? "Edit settings" : "Add new"}</button>}
      </div>
      {error && <div className="alert alert-danger">{error}</div>}
      {showForm && <form className="admin-panel mb-4" onSubmit={save}>
        <h2>{current.settings ? "Restaurant settings" : `New ${module}`}</h2>
        <div className="row">
          {fields.map((field) => <div className="col-md-6 mb-3" key={field}><label className="form-label text-capitalize">{field.replaceAll("_"," ")}</label><input className="form-control" value={form[field] ?? ""} onChange={(e) => setForm({ ...form, [field]: e.target.value })} required={["name","price","category","image_url"].includes(field)} /></div>)}
        </div>
        {module === "menu" && <div className="form-check mb-3"><input className="form-check-input" type="checkbox" checked={!!form.available} onChange={(e) => setForm({ ...form, available: e.target.checked })} /> <label className="form-check-label">Available</label></div>}
        <button className="btn btn-gold me-2">Save</button><button type="button" className="btn btn-outline-secondary" onClick={() => setShowForm(false)}>Cancel</button>
      </form>}
      <div className="admin-panel table-responsive">
        {!rows.length ? <p className="text-muted mb-0">No records found.</p> : <table className="table align-middle"><thead><tr>{Object.keys(rows[0]).slice(0,8).map((key) => <th key={key}>{key.replaceAll("_"," ")}</th>)}<th>Actions</th></tr></thead>
          <tbody>{rows.map((row) => <tr key={row.id}>{Object.entries(row).slice(0,8).map(([key,value]) => <td key={key}>{key.toLowerCase().includes("status") && current.statuses ? <select className="form-select form-select-sm" value={value} onChange={(e) => updateStatus(row,e.target.value)}>{current.statuses.map((status) => <option key={status}>{status}</option>)}</select> : String(value ?? "")}</td>)}<td>          {(module === "menu" || module === "gallery") && <><button className="btn btn-sm btn-outline-secondary me-1" onClick={() => { setForm(row); setShowForm(true); }}>Edit</button><button className="btn btn-sm btn-outline-danger" onClick={() => remove(row)}>Delete</button></>}</td></tr>)}</tbody></table>}
      </div>
    </div>
  );
}
