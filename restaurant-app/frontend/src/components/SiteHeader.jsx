import { Link } from "react-router-dom";

export default function SiteHeader({ admin = false }) {
  return (
    <nav className="navbar navbar-expand-lg navbar-dark site-navbar">
      <div className="container">
        <Link className="navbar-brand" to="/">Spice <span className="text-gold">Garden</span></Link>
        <div className="ms-auto d-flex gap-2">
          {!admin && <Link className="btn btn-outline-light" to="/cart">Cart</Link>}
          {!admin && <Link className="btn btn-gold" to="/admin/login">Admin</Link>}
          {admin && <Link className="btn btn-outline-light" to="/">Customer site</Link>}
        </div>
      </div>
    </nav>
  );
}
