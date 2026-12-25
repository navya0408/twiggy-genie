import { useState } from "react";
import { api } from "./api";

const ALLERGENS = ["dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"];
const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const DIETS = { veg: "Vegetarian", jain: "Jain", eggetarian: "Eggetarian", nonveg: "Non-vegetarian" };

export default function Login({ onToken }) {
  const [signup, setSignup] = useState(false);
  const [f, setF] = useState({ name: "", email: "", password: "", diet: "veg", allergens: [], other_allergies: "", city: "Bengaluru", budget: 500, address: "" });
  const [error, setError] = useState("");
  const set = (key) => (e) => setF({ ...f, [key]: e.target.value });
  const toggle = (a) => setF({ ...f, allergens: f.allergens.includes(a) ? f.allergens.filter((x) => x !== a) : [...f.allergens, a] });

  async function submit(e) {
    e.preventDefault();
    setError("");
    try {
      const res = await api(`/api/auth/${signup ? "signup" : "login"}`, { body: signup ? f : { email: f.email, password: f.password } });
      onToken((await res.json()).token);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="auth">
      <section className="hero">
        <div className="brand"><h1>Twiggy Genie</h1></div>
        <h2>{signup ? "Personalize your" : "Just say what you’re"} <em>{signup ? "food experience." : "craving."}</em></h2>
        <p>Order by chat or voice. Your diet and allergies are checked every time, and nothing is ordered until you say yes.</p>
        <div className="chips features"><span>Smart suggestions</span><span>Diet and allergy checks</span><span>Live tracking</span></div>
      </section>
      <form className="card login" onSubmit={submit}>
        <h2>{signup ? "Create your account" : "Welcome back"}</h2>
        {signup && <label>Name<input value={f.name} onChange={set("name")} maxLength={50} required /></label>}
        <label>Email<input type="email" value={f.email} onChange={set("email")} required /></label>
        <label>Password<input type="password" value={f.password} onChange={set("password")} required minLength={8} placeholder="At least 8 characters" /></label>
        {signup && (
          <>
            <span className="label">Diet preference</span>
            <div className="chips">{Object.entries(DIETS).map(([v, n]) => <button type="button" key={v} className={f.diet === v ? "chip on" : "chip"} onClick={() => setF({ ...f, diet: v })}>{n}</button>)}</div>
            <div className="two">
              
              <label>City<select value={f.city} onChange={set("city")}>{CITIES.map((c) => <option key={c}>{c}</option>)}</select></label>
            </div>
            <label>Delivery address<input value={f.address} onChange={set("address")} /></label>
            <label>Usual budget (₹)<input type="number" min="1" value={f.budget} onChange={set("budget")} /></label>
            <span className="label">Allergies</span>
            <div className="chips">
              {ALLERGENS.map((a) => (
                <button type="button" key={a} aria-pressed={f.allergens.includes(a)} className={f.allergens.includes(a) ? "chip on" : "chip"} onClick={() => toggle(a)}>{a.replace("_", " ")}</button>
              ))}
            </div>
            <label>Other allergies<input value={f.other_allergies} onChange={set("other_allergies")} maxLength={200} placeholder="mushroom, mango" /></label>
            <small>Menus don’t list ingredients for these, so we can only block dishes named after them. Please check with the restaurant.</small>
          </>
        )}
        {error && <p className="error">{error}</p>}
        <button>{signup ? "Sign up" : "Log in"}</button>
        <button type="button" className="link" onClick={() => setSignup(!signup)}>
          {signup ? "I already have an account" : "New here? Create an account"}
        </button>
      </form>
    </div>
  );
}
