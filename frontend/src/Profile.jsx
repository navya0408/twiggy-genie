import { useEffect, useState } from "react";
import { api } from "./api";

const ALLERGENS = ["dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"];
const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const DIETS = { veg: "Vegetarian", jain: "Jain", eggetarian: "Eggetarian", nonveg: "Non-vegetarian" };

export default function Profile({ token, onFail }) {
  const [p, setP] = useState(null);
  const [note, setNote] = useState("");
  useEffect(() => { api("/api/profile", { token }).then((r) => r.json()).then(setP).catch(onFail); }, []);
  if (!p) return <p>Loading…</p>;
  const change = (values) => { setNote(""); setP({ ...p, ...values }); };
  const set = (k) => (e) => change({ [k]: e.target.value });
  const toggle = (a) => change({ allergens: p.allergens.includes(a) ? p.allergens.filter((x) => x !== a) : [...p.allergens, a] });

  async function save(e) {
    e.preventDefault();
    try {
      // A new city needs a new location, so the old coordinates are not sent.
      const res = await api("/api/profile", { token, method: "PUT", body: { ...p, lat: null, lng: null } });
      setP(await res.json());
      setNote("Saved");
    } catch (err) {
      setNote(err.message);
    }
  }

  return (
    <form className="profile orders" onSubmit={save}>
      <div className="avatar"><span className="logo">{(p.name || p.email)[0].toUpperCase()}</span><div><h1>{p.name || "Your profile"}</h1><small>{p.email}</small></div></div>
      <section>
        <h2>Personal details</h2>
        <div className="grid">
          <label>Name<input value={p.name} onChange={set("name")} maxLength={50} /></label>
          <label>City<select value={p.city} onChange={set("city")}>{CITIES.map((c) => <option key={c}>{c}</option>)}</select></label>
        </div>
        <label>Delivery address<input value={p.address} onChange={set("address")} /></label>
      </section>
      <section>
        <h2>Food preferences</h2>
        <span className="label">Diet</span>
        <div className="chips">{Object.entries(DIETS).map(([v, n]) => <button type="button" key={v} className={p.diet === v ? "chip on" : "chip"} onClick={() => change({ diet: v })}>{n}</button>)}</div>
        <label>Usual budget (₹)<input type="number" min="1" value={p.budget} onChange={set("budget")} /></label>
      </section>
      <section>
        <h2>Allergies</h2>
        <div className="chips">{ALLERGENS.map((a) => <button type="button" key={a} aria-pressed={p.allergens.includes(a)} className={p.allergens.includes(a) ? "chip on" : "chip"} onClick={() => toggle(a)}>{a.replace("_", " ")}</button>)}</div>
        <label>Other allergies<input value={p.other_allergies} onChange={set("other_allergies")} maxLength={200} placeholder="mushroom, mango" /></label>
        <small>Menus don’t list ingredients for these, so only dishes named after them are blocked.</small>
      </section>
      <button className="save">Save changes</button>
      <span className="status">{note}</span>
    </form>
  );
}
