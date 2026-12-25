import { useEffect, useState } from "react";
import { api } from "./api";

export default function Group({ code }) {
  const [data, setData] = useState(null);
  const [friend, setFriend] = useState("");
  const [note, setNote] = useState("");
  const [diet, setDiet] = useState("nonveg");
  const [allergens, setAllergens] = useState([]);
  const toggle = (a) => setAllergens(allergens.includes(a) ? allergens.filter((x) => x !== a) : [...allergens, a]);
  const load = () => api(`/api/group/${code}?diet=${diet}&allergens=${allergens}`).then((r) => r.json()).then(setData).catch((e) => setNote(e.message));
  useEffect(() => { load(); }, [diet, allergens]);

  async function add(dish) {
    if (!friend.trim()) return setNote("Type your name first");
    try {
      await api(`/api/group/${code}/items`, { body: { friend, dish_id: dish.id, diet, allergens } });
      setNote(`Added ${dish.name}`);
      load();
    } catch (e) {
      setNote(e.message);
    }
  }

  return (
    <div className="card login">
      <h1>Group order</h1>
      {data && <h2>{data.restaurant}</h2>}
      <input placeholder="Your name" value={friend} maxLength={30} onChange={(e) => setFriend(e.target.value)} />
      <label>Your diet
        <select value={diet} onChange={(e) => setDiet(e.target.value)}>
          <option value="nonveg">Non-vegetarian</option><option value="veg">Vegetarian</option>
          <option value="eggetarian">Eggetarian</option><option value="jain">Jain</option>
        </select>
      </label>
      <span className="label">Your allergies</span>
      <div className="chips">
        {["dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"].map((a) => (
          <button type="button" key={a} className={allergens.includes(a) ? "chip on" : "chip"} onClick={() => toggle(a)}>{a.replace("_", " ")}</button>
        ))}
      </div>
      {note && <p className="status">{note}</p>}
      {data?.log.map((line, i) => <div className="step" key={i}>{line}</div>)}
      {data?.dishes.map((d) => (
        <div className="line" key={d.id}>
          <span>{d.name}, ₹{d.price} <small>{d.allergens.join(", ")}</small></span>
          <button onClick={() => add(d)}>Add</button>
        </div>
      ))}
    </div>
  );
}
