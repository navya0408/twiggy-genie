import { useState } from "react";
import { api } from "./api";

const ALLERGENS = ["dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"];
const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];

export default function Login({ onToken }) {
  const [signup, setSignup] = useState(false);
  const [f, setF] = useState({ email: "", password: "", diet: "veg", allergens: [], city: "Bengaluru", budget: 500, address: "" });
  const [error, setError] = useState("");
  const set = (key) => (e) => setF({ ...f, [key]: e.target.value });
  const toggle = (a) => setF({ ...f, allergens: f.allergens.includes(a) ? f.allergens.filter((x) => x !== a) : [...f.allergens, a] });

  async function submit(e) {
    e.preventDefault();
    try {
      const res = await api(`/api/auth/${signup ? "signup" : "login"}`, { body: signup ? f : { email: f.email, password: f.password } });
      onToken((await res.json()).token);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form className="card login" onSubmit={submit}>
      <h1>Twiggy Genie</h1>
      <input type="email" placeholder="Email" value={f.email} onChange={set("email")} required />
      <input type="password" placeholder="Password (8+ characters)" value={f.password} onChange={set("password")} required minLength={8} />
      {signup && (
        <>
          <select value={f.diet} onChange={set("diet")}>
            {["veg", "jain", "eggetarian", "nonveg"].map((d) => <option key={d}>{d}</option>)}
          </select>
          <select value={f.city} onChange={set("city")}>{CITIES.map((c) => <option key={c}>{c}</option>)}</select>
          <input placeholder="Address" value={f.address} onChange={set("address")} />
          <label>Budget (₹) <input type="number" min="1" value={f.budget} onChange={set("budget")} /></label>
          <fieldset>
            <legend>Allergies</legend>
            {ALLERGENS.map((a) => (
              <label key={a}><input type="checkbox" checked={f.allergens.includes(a)} onChange={() => toggle(a)} />{a.replace("_", " ")}</label>
            ))}
          </fieldset>
        </>
      )}
      {error && <p className="error">{error}</p>}
      <button>{signup ? "Sign up" : "Log in"}</button>
      <button type="button" className="link" onClick={() => setSignup(!signup)}>
        {signup ? "I already have an account" : "Create an account"}
      </button>
    </form>
  );
}
