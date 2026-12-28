import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
});

export function adminHeaders() {
  return { Authorization: `Bearer ${localStorage.getItem("admin_token") || ""}` };
}
