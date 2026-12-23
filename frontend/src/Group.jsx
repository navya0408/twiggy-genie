import { useEffect, useState } from "react";
import { api } from "./api";

export default function Group({ code }) {
  const [data, setData] = useState(null);
  const [friend, setFriend] = useState("");
  const [note, setNote] = useState("");
  const load = () => api(`/api/group/${code}`).then((r) => r.json()).then(setData).catch((e) => setNote(e.message));
  useEffect(() => { load(); }, []);

  async function add(dish) {
    if (!friend.trim()) return setNote("Type your name first");
    try {
      await api(`/api/group/${code}/items`, { body: { friend, dish_id: dish.id } });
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
      <p>Check the allergens yourself: the list is filtered for the host, not for you.</p>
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
