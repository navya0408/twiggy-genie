import { useEffect, useState } from "react";
import { api } from "./api";

const STAGES = { PLACED: "Placed", ACCEPTED: "Accepted", PREPARING: "Preparing", OUT_FOR_DELIVERY: "On the way", DELIVERED: "Delivered" };

export default function Orders({ token, onFail }) {
  const [orders, setOrders] = useState(null);
  const [note, setNote] = useState("");
  const load = () => api("/api/orders", { token }).then((r) => r.json()).then(setOrders)
    .catch((e) => { setNote(e.message); onFail(e); });

  // Refresh every 10 seconds while this page is open.
  useEffect(() => {
    load();
    const timer = setInterval(load, 10000);
    return () => clearInterval(timer);
  }, []);

  async function cancel(id) {
    try {
      await api(`/api/orders/${id}/cancel`, { token, method: "POST" });
      setNote(`Order #${id} cancelled`);
    } catch (e) {
      setNote(e.message);
    }
    load();
  }

  const step = (status) => Object.keys(STAGES).indexOf(status);

  return (
    <div className="orders">
      <h1>My Orders</h1>
      {note && <p className="status">{note}</p>}
      {orders?.length === 0 && <p>You have no orders yet.</p>}
      {orders?.map((o) => (
        <div className="order" key={o.order_id}>
          <div className="line"><strong>Order #{o.order_id} · {o.restaurant}</strong><strong>₹{o.total}</strong></div>
          <small>{new Date(o.placed_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}</small>
          {o.items.map((i) => (
            <div className="line" key={i.dish_id}><span>{i.quantity} × {i.name}{i.note && <small> ({i.note})</small>}</span><span>₹{i.price * i.quantity}</span></div>
          ))}
          {o.status === "CANCELLED" ? <p className="error">Cancelled</p> : (
            <div className="track">
              {Object.values(STAGES).map((label, n) => <span key={label} className={n <= step(o.status) ? "done" : ""}><b>{n <= step(o.status) ? "✓" : n + 1}</b>{label}</span>)}
            </div>
          )}
          {["PLACED", "ACCEPTED"].includes(o.status) && <button className="ghost" onClick={() => cancel(o.order_id)}>Cancel order</button>}
        </div>
      ))}
    </div>
  );
}
