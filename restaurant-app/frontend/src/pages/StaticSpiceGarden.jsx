import { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { add } from "../store";

function loadCss(href) {
  if (document.querySelector(`link[data-static-css="${href}"]`)) return;
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = href;
  link.dataset.staticCss = href;
  document.head.appendChild(link);
}

export default function StaticSpiceGarden() {
  const [error, setError] = useState("");
  const dispatch=useDispatch();
  const navigate=useNavigate();

  useEffect(() => {
    loadCss("/reference-static/vendor/bootstrap/bootstrap.min.css");
    loadCss("/reference-static/vendor/bootstrap-icons/bootstrap-icons.min.css");
    loadCss("/reference-static/style.css");

    let active = true;
    const listeners=new AbortController();
    fetch("/reference-static/index.html")
      .then((response) => {
        if (!response.ok) throw new Error("Static page could not be loaded.");
        return response.text();
      })
      .then(async (html) => {
        if (!active) return;
        const documentParsed = new DOMParser().parseFromString(html, "text/html");
        const body = documentParsed.body;
        body.querySelectorAll("[src]").forEach((element) => {
          const value = element.getAttribute("src");
          if (value && !/^(?:https?:|\/)/.test(value)) element.setAttribute("src", `/reference-static/${value}`);
        });
        body.querySelectorAll("script").forEach((script) => script.remove());
        const navList = body.querySelector(".site-navbar .navbar-nav");
        if (navList && !navList.querySelector('[href="/admin/login"]')) {
          const item = document.createElement("li");
          item.className = "nav-item ms-lg-2";
          item.innerHTML = '<a class="btn btn-outline-light nav-booking" href="/admin/login">Admin</a>';
          navList.appendChild(item);
          const more = document.createElement("li");
          more.className = "nav-item";
          more.innerHTML = '<a class="nav-link" href="/cart">Cart</a><a class="nav-link" href="/customer">Email verification</a>';
          navList.appendChild(more);
        }
        const mount = document.getElementById("static-site");
        mount.innerHTML = body.innerHTML;
        mount.querySelectorAll("form").forEach(form=>form.addEventListener("submit",event=>event.preventDefault(),{signal:listeners.signal}));

        const year = mount.querySelector("#current-year");
        if (year) year.textContent = String(new Date().getFullYear());

        const nav = mount.querySelector(".site-navbar");
        const backToTop = mount.querySelector("#back-to-top");
        const updateScrollState = () => {
          nav?.classList.toggle("navbar-scrolled", window.scrollY > 24);
          backToTop?.classList.toggle("visible", window.scrollY > 500);
        };
        window.addEventListener("scroll", updateScrollState, { passive: true, signal:listeners.signal });
        updateScrollState();
        backToTop?.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

        mount.querySelectorAll(".filter-btn").forEach((button) => {
          button.addEventListener("click", () => {
            mount.querySelectorAll(".filter-btn").forEach((filterButton) => {
              const activeFilter = filterButton === button;
              filterButton.classList.toggle("active", activeFilter);
              filterButton.setAttribute("aria-pressed", String(activeFilter));
            });
            mount.querySelectorAll(".menu-item").forEach((item) => {
              item.classList.toggle("is-hiding", button.dataset.filter !== "all" && item.dataset.category !== button.dataset.filter);
            });
          });
        });

        const menuGrid=mount.querySelector(".menu-grid");
        const note=mount.querySelector(".demo-note");
        // While fetching or disconnected, never present simulated ordering as live.
        mount.querySelectorAll(".btn-order").forEach(button=>{button.disabled=true;});
        if(note) note.textContent="Loading the database menu…";
        try {
          const {data}=await api.get("/menu");
          if(!active) return;
          const template=menuGrid?.querySelector(".menu-item");
          if(template){
            const card=template.cloneNode(true);
            menuGrid.replaceChildren();
            for(const dish of data.items||[]){
              const element=card.cloneNode(true);
              element.dataset.category=dish.category;
              element.querySelector("h3").textContent=dish.name;
              element.querySelector(".food-price").textContent="₹"+dish.price;
              element.querySelector(".food-card-body p").textContent=dish.description||"";
              const photo=element.querySelector("img");
              if(dish.image_url && (/^https:\/\//.test(dish.image_url)||dish.image_url.startsWith("/reference-static/"))) photo.src=dish.image_url;
              else photo.remove();
              element.querySelector(".food-tag")?.remove();
              const button=element.querySelector(".btn-order");
              button.disabled=!dish.available;
              button.textContent="Order Now";
              button.addEventListener("click",()=>{dispatch(add(dish));navigate("/cart");},{signal:listeners.signal});
              menuGrid.appendChild(element);
            }
          }
          if(note) note.textContent=(data.items||[]).length?"Database menu · Razorpay TEST payments only. No actual food orders.":"No menu dishes are currently available.";
        } catch {
          if(!active) return;
          if(note) note.textContent="Database unavailable. Sample dishes are display-only; ordering is disabled.";
        }
        mount.querySelectorAll("form").forEach((form) => {
          const disclaimer=form.querySelector(".form-disclaimer");
          if(disclaimer) disclaimer.textContent="Portfolio demonstration. Use fictional contact details; submitted details are recorded in the local database, not sent to a restaurant.";
          form.addEventListener("submit", async (event) => {
            event.preventDefault();
            if (!form.checkValidity()) {
              form.classList.add("was-validated");
              form.querySelector(":invalid")?.focus();
              return;
            }
            const response = form.querySelector(".form-response");
            const button=form.querySelector('button[type="submit"]');
            const values=Object.fromEntries(new FormData(form));
            const reservation=form.id==="reservation-form";
            const payload=reservation?{...values,time_slot:values.time,guests:parseInt(values.guests,10)}:values;
            button.disabled=true;
            try {
              await api.post(reservation?"/reservations":"/messages",payload);
              if(response){
                response.textContent=reservation?"Demo reservation request recorded. No real table is booked.":"Demo message recorded.";
                response.className="form-response success";
              }
              form.reset();
            } catch(err) {
              if(response){
                response.textContent=err.response?.data?.error||"The local backend is unavailable; nothing was submitted.";
                response.className="form-response text-danger";
              }
            } finally {button.disabled=false;}
          },{signal:listeners.signal});
        });
      })
      .catch((requestError) => active && setError(requestError.message));

    return () => {
      active = false;
      listeners.abort();
      document.querySelector('link[data-static-css="/reference-static/style.css"]')?.remove();
    };
  }, [dispatch,navigate]);

  return (
    <>
      {error && <div className="alert alert-danger m-3">{error}</div>}
      <div id="static-site" />
    </>
  );
}
