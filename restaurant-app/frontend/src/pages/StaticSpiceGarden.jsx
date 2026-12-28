import { useEffect, useState } from "react";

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

  useEffect(() => {
    loadCss("/reference-static/vendor/bootstrap/bootstrap.min.css");
    loadCss("/reference-static/vendor/bootstrap-icons/bootstrap-icons.min.css");
    loadCss("/reference-static/style.css");

    let active = true;
    fetch("/reference-static/index.html")
      .then((response) => {
        if (!response.ok) throw new Error("Static page could not be loaded.");
        return response.text();
      })
      .then((html) => {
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
        }
        const mount = document.getElementById("static-site");
        mount.innerHTML = body.innerHTML;

        const year = mount.querySelector("#current-year");
        if (year) year.textContent = String(new Date().getFullYear());

        const nav = mount.querySelector(".site-navbar");
        const backToTop = mount.querySelector("#back-to-top");
        const updateScrollState = () => {
          nav?.classList.toggle("navbar-scrolled", window.scrollY > 24);
          backToTop?.classList.toggle("visible", window.scrollY > 500);
        };
        window.addEventListener("scroll", updateScrollState, { passive: true });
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

        mount.querySelectorAll(".btn-order").forEach((button) => {
          button.addEventListener("click", () => {
            const toastMessage = mount.querySelector("#toast-message");
            if (toastMessage) toastMessage.textContent = `${button.dataset.dish} is available. Online ordering will be connected to checkout.`;
            if (window.bootstrap?.Toast) window.bootstrap.Toast.getOrCreateInstance(mount.querySelector("#demo-toast")).show();
          });
        });

        mount.querySelectorAll("form").forEach((form) => {
          form.addEventListener("submit", (event) => {
            event.preventDefault();
            if (!form.checkValidity()) {
              form.classList.add("was-validated");
              form.querySelector(":invalid")?.focus();
              return;
            }
            const response = form.querySelector(".form-response");
            if (response) {
              response.textContent = "Your details passed validation. Backend submission can be connected here.";
              response.className = "form-response success";
            }
          });
        });
      })
      .catch((requestError) => active && setError(requestError.message));

    return () => {
      active = false;
      document.querySelector('link[data-static-css="/reference-static/style.css"]')?.remove();
    };
  }, []);

  return (
    <>
      {error && <div className="alert alert-danger m-3">{error}</div>}
      <div id="static-site" />
    </>
  );
}
