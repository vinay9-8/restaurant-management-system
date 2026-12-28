import { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { add } from "../store";
import SiteHeader from "../components/SiteHeader";

export default function CustomerHome() {
  const [menu, setMenu] = useState([]);
  const [category,setCategory] = useState("all");
  const [cartMessage,setCartMessage]=useState("");
  const [error, setError] = useState("");
  const [gallery, setGallery] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [message, setMessage] = useState({ name:"", email:"", subject:"", message:"" });
  const [review, setReview] = useState({ name:"", rating:"5", comment:"" });
  const [feedback, setFeedback] = useState("");
  const [otp, setOtp] = useState({ email:"", code:"" });
  const [otpSent, setOtpSent] = useState(false);
  const dispatch = useDispatch();
  useEffect(() => {
    api.get("/menu").then(({ data }) => setMenu(data.items || [])).catch(() => setError("Menu could not be loaded."));
    api.get("/gallery").then(({ data }) => setGallery(data.items || [])).catch(() => {});
    api.get("/reviews").then(({ data }) => setReviews(data.items || [])).catch(() => {});
  }, []);
  const submitMessage = async (event) => { event.preventDefault(); try { await api.post("/messages", message); setFeedback("Message sent."); setMessage({ name:"", email:"", subject:"", message:"" }); } catch (requestError) { setFeedback(requestError.response?.data?.error || "Message failed."); } };
  const submitReview = async (event) => { event.preventDefault(); try { await api.post("/reviews", review); setFeedback("Review submitted for moderation."); setReview({ name:"", rating:"5", comment:"" }); } catch (requestError) { setFeedback(requestError.response?.data?.error || "Review failed."); } };
  const requestOtp = async (event) => { event.preventDefault(); try { await api.post("/otp/request",{ email:otp.email }); setOtpSent(true); setFeedback("Verification code sent."); } catch (requestError) { setFeedback(requestError.response?.data?.error || "OTP request failed."); } };
  const verifyOtp = async (event) => { event.preventDefault(); try { await api.post("/otp/verify",{ email:otp.email, otp:otp.code }); setFeedback("Email verified."); } catch (requestError) { setFeedback(requestError.response?.data?.error || "OTP verification failed."); } };
  return (
    <>
      <SiteHeader />
      <header className="hero text-center text-white d-flex align-items-center">
        <div className="container">
          <p className="eyebrow">A little taste of something wonderful</p>
          <p className="small">Portfolio demonstration · test payments and sample reservations only</p>
          <h1>Good Food, <em>Great Memories.</em></h1>
          <div className="d-flex justify-content-center gap-3 mt-4">
            <a className="btn btn-gold" href="#menu">Explore menu</a>
            <Link className="btn btn-outline-light" to="/reservation">Book a table</Link>
          </div>
        </div>
      </header>
      <main className="container py-5" id="menu">
        <h2 className="section-title text-center mb-4">Our Menu</h2>
        {error && <div className="alert alert-danger">{error}</div>}
        <div className="d-flex justify-content-center flex-wrap gap-2 mb-4" aria-label="Filter menu">{["all",...new Set(menu.map(item=>item.category))].map(name=><button key={name} className={category===name?"btn btn-gold":"btn btn-outline-secondary"} onClick={()=>setCategory(name)} aria-pressed={category===name}>{name}</button>)}</div>
        {cartMessage && <div className="alert alert-success" role="status">{cartMessage} <Link to="/cart">View cart</Link></div>}
        {!menu.length && !error && <p className="text-center">No dishes are available yet.</p>}
        <div className="row g-4">
          {menu.filter(item=>category==="all"||item.category===category).map((item) => (
            <div className="col-md-4" key={item.id}>
              <article className="card h-100">
                {item.image_url && <img className="card-img-top menu-image" src={item.image_url} alt="" />}
                <div className="card-body">
                  <h3 className="h5">{item.name}</h3>
                  <p>{item.description}</p>
                  <div className="d-flex justify-content-between align-items-center">
                    <strong>₹{item.price}</strong>
                    <button className="btn btn-gold" disabled={!item.available} onClick={() => {dispatch(add(item));setCartMessage(item.name+" added to cart.");}}>{item.available ? "Order now" : "Out of stock"}</button>
                  </div>
                </div>
              </article>
            </div>
          ))}
        </div>
      </main>
      <section className="container py-5" id="gallery">
        <h2 className="section-title text-center mb-4">A Feast for the Eyes</h2>
        <div className="row g-3">{gallery.map((item) => <div className="col-md-4" key={item.id}><img className="img-fluid rounded w-100" src={item.image_url} alt={item.caption || ""} /></div>)}</div>
      </section>
      <section className="container py-5" id="reviews">
        <h2 className="section-title text-center mb-4">A Seat at Our Table</h2>
        <div className="row g-3">{reviews.map((item) => <div className="col-md-4" key={item.id}><div className="card card-body h-100"><strong>{item.name}</strong><div aria-label={`${item.rating} stars`}>{"★".repeat(item.rating)}{"☆".repeat(5-item.rating)}</div><p>{item.comment}</p></div></div>)}</div>
        <form className="card card-body mt-4" onSubmit={submitReview}><h3 className="h5">Submit a review</h3><input className="form-control mb-2" placeholder="Name" value={review.name} onChange={(e) => setReview({...review,name:e.target.value})} required /><select className="form-select mb-2" value={review.rating} onChange={(e) => setReview({...review,rating:e.target.value})}>{[1,2,3,4,5].map(n => <option key={n} value={n}>{n} stars</option>)}</select><textarea className="form-control mb-2" placeholder="Review" value={review.comment} onChange={(e) => setReview({...review,comment:e.target.value})} required /><button className="btn btn-gold">Submit review</button></form>
      </section>
      <section className="container py-5" id="contact">
        <h2 className="section-title mb-4">Let's Connect</h2>
        {feedback && <div className="alert alert-info">{feedback}</div>}
        <form className="card card-body" onSubmit={submitMessage}>
          {["name","email","subject"].map((field) => <input key={field} className="form-control mb-2" type={field === "email" ? "email" : "text"} placeholder={field} value={message[field]} onChange={(e) => setMessage({...message,[field]:e.target.value})} required={field !== "subject"} />)}
          <textarea className="form-control mb-2" placeholder="Message" value={message.message} onChange={(e) => setMessage({...message,message:e.target.value})} required />
          <button className="btn btn-gold">Send message</button>
        </form>
      </section>
      <section className="container py-5">
        <h2 className="section-title mb-4">Email verification (approved test addresses only)</h2>
        <form className="card card-body" onSubmit={otpSent ? verifyOtp : requestOtp}>
          <input className="form-control mb-2" type="email" placeholder="Email" value={otp.email} onChange={(e) => setOtp({...otp,email:e.target.value})} required />
          {otpSent && <input className="form-control mb-2" inputMode="numeric" placeholder="6-digit code" value={otp.code} onChange={(e) => setOtp({...otp,code:e.target.value})} required />}
          <button className="btn btn-gold">{otpSent ? "Verify email" : "Send code"}</button>
        </form>
      </section>
      <footer className="site-navbar text-white text-center py-4">Spice Garden · Portfolio demo · <a className="text-gold" href="/reference-static/index.html">Original design preview</a></footer>
    </>
  );
}
