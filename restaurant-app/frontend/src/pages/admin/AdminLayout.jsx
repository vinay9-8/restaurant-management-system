import { Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import Dashboard from "./Dashboard";
import ResourceManager from "./ResourceManager";
import SiteHeader from "../../components/SiteHeader";

const modules = [
  ["", "Dashboard"],
  ["orders", "Orders"],
  ["reservations", "Reservations"],
  ["blocked-slots", "Blocked slots"],
  ["menu", "Menu"],
  ["messages", "Messages"],
  ["reviews", "Reviews"],
  ["gallery", "Gallery"],
  ["settings", "Site settings"],
];

export default function AdminLayout() {
  const token = localStorage.getItem("admin_token");
  const navigate = useNavigate();
  if (!token) return <Navigate to="/admin/login" replace />;
  const logout = () => { localStorage.removeItem("admin_token"); navigate("/admin/login"); };
  return (
    <>
      <SiteHeader admin />
      <div className="admin-shell">
        <aside className="admin-sidebar">
          <div className="admin-brand">Spice Garden <span>Admin</span></div>
          <nav>
            {modules.map(([path, label]) => <NavLink end={!path} key={label} to={path ? `/admin/${path}` : "/admin"}>{label}</NavLink>)}
          </nav>
          <button className="btn btn-outline-light m-3" onClick={logout}>Logout</button>
        </aside>
        <main className="admin-main">
          <Routes>
            <Route index element={<Dashboard />} />
            <Route path="orders" element={<ResourceManager module="orders" />} />
            <Route path="reservations" element={<ResourceManager module="reservations" />} />
            <Route path="blocked-slots" element={<ResourceManager module="blocked_slots" />} />
            <Route path="menu" element={<ResourceManager module="menu" />} />
            <Route path="messages" element={<ResourceManager module="messages" />} />
            <Route path="reviews" element={<ResourceManager module="reviews" />} />
            <Route path="gallery" element={<ResourceManager module="gallery" />} />
            <Route path="settings" element={<ResourceManager module="settings" />} />
          </Routes>
        </main>
      </div>
    </>
  );
}
