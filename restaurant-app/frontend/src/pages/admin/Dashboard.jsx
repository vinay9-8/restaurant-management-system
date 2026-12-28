import { useEffect, useState } from "react";
import { api, adminHeaders } from "../../api/client";

export default function Dashboard() {
  const [data, setData] = useState({});
  const [error, setError] = useState("");
  useEffect(() => {
    api.get("/admin/dashboard", { headers: adminHeaders() }).then(({ data }) => setData(data)).catch((requestError) => setError(requestError.response?.data?.error || "Unable to load dashboard."));
  }, []);
  const overview = data.overview || {};
  return (
    <div>
      <div className="admin-page-heading"><div><p>Operations</p><h1>Dashboard</h1></div></div>
      {error && <div className="alert alert-danger">{error}</div>}
      <div className="row g-3">
        {Object.entries(overview).map(([key, value]) => <div className="col-sm-6 col-xl-3" key={key}><div className="metric-card"><span>{key.replaceAll("_", " ")}</span><strong>{value}</strong></div></div>)}
      </div>
      <section className="admin-panel mt-4">
        <h2>Reports</h2>
        <div className="row">
          {Object.entries(data.reports || {}).map(([name, rows]) => <div className="col-lg-6 mb-3" key={name}><h3 className="h6 text-capitalize">{name.replaceAll("_"," ")}</h3>{!rows.length ? <p className="text-muted">No data.</p> : <ul>{rows.slice(0,5).map((row,index) => <li key={index}>{Object.entries(row).map(([key,value]) => `${key}: ${value}`).join(", ")}</li>)}</ul>}</div>)}
        </div>
      </section>
    </div>
  );
}
