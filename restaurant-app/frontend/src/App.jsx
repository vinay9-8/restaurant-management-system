import { Navigate, Route, Routes } from "react-router-dom";
import StaticSpiceGarden from "./pages/StaticSpiceGarden";
import CustomerHome from "./pages/CustomerHome";
import CartPage from "./pages/CartPage";
import ReservationPage from "./pages/ReservationPage";
import AdminLogin from "./pages/admin/AdminLogin";
import AdminLayout from "./pages/admin/AdminLayout";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<StaticSpiceGarden />} />
      <Route path="/customer" element={<CustomerHome />} />
      <Route path="/cart" element={<CartPage />} />
      <Route path="/reservation" element={<ReservationPage />} />
      <Route path="/admin/login" element={<AdminLogin />} />
      <Route path="/admin/*" element={<AdminLayout />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
