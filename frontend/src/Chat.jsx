import { useEffect, useRef, useState } from "react";
import { api, readEvents } from "./api";

export default function Chat({ token, onLogout }) {
  const [messages, setMessages] = useState([{ role: "genie", text: "Hi! What would you like to eat?" }]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [steps, setSteps] = useState([]);
  const [waiting, setWaiting] = useState(false);
  const [cart, setCart] = useState({ items: [], total: 0 });
  const [orderId, setOrderId] = useState(null);
  const [order, setOrder] = useState(null);
  const end = useRef(null);

  const fail = (err) => err.status === 401 && onLogout();
  const loadCart = () => api("/api/cart", { token }).then((r) => r.json()).then(setCart).catch(fail);
  useEffect(() => { loadCart(); }, []);
  useEffect(() => { end.current?.scrollIntoView(); }, [messages, steps]);

  useEffect(() => {
    if (!orderId) return;
    const stop = new AbortController();
    fetch(`/api/orders/${orderId}/stream`, { headers: { Authorization: `Bearer ${token}` }, signal: stop.signal })
      .then((res) => readEvents(res, (_, data) => {
        setOrder(data);
        setMessages((m) => [...m, { role: "status", text: `Order #${data.order_id}: ${data.status.replaceAll("_", " ")}` }]);
      }))
      .catch(() => {});
    return () => stop.abort();
  }, [orderId]);

  async function send(message) {
    if (!message.trim() || busy) return;
    setText("");
    setBusy(true);
    setWaiting(false);
    setMessages((m) => [...m, { role: "you", text: message }]);
    const trace = [];
    try {
      const res = await api("/api/chat/stream", { token, body: { message } });
      await readEvents(res, (name, data) => {
        if (name === "tool") {
          trace.push(data);
          setSteps([...trace]);
          loadCart();
          return;
        }
        setMessages((m) => [...m, { role: "genie", text: data.reply, trace: [...trace] }]);
        setWaiting(data.awaiting_confirmation);
        const placed = data.reply.match(/^Order #(\d+) placed/);
        if (placed) setOrderId(placed[1]);
      });
    } catch (err) {
      fail(err);
      setMessages((m) => [...m, { role: "genie", text: err.message }]);
    }
    setSteps([]);
    setBusy(false);
    loadCart();
  }

  const Trace = ({ items }) => items.map((t, i) => (
    <div className="step" key={i}>{t.ok ? "✓" : "✗"} {t.tool} <code>{JSON.stringify(t.args)}</code></div>
  ));

  return (
    <div className="layout">
      <main className="card">
        <header><h1>Twiggy Genie</h1><button className="link" onClick={onLogout}>Log out</button></header>
        <div className="messages">
          {messages.map((m, i) => (
            <div key={i} className={`msg ${m.role}`}>
              {m.trace?.length > 0 && <details><summary>{m.trace.length} tool calls</summary><Trace items={m.trace} /></details>}
              {m.text}
            </div>
          ))}
          {busy && <div className="msg genie"><Trace items={steps} />Working…</div>}
          <div ref={end} />
        </div>
        {waiting && <div className="row"><button onClick={() => send("yes")}>Yes, order</button><button className="link" onClick={() => send("no")}>No</button></div>}
        <form className="row" onSubmit={(e) => { e.preventDefault(); send(text); }}>
          <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Spicy veg food under ₹300" maxLength={500} />
          <button disabled={busy}>Send</button>
        </form>
      </main>
      <aside className="card">
        <h2>Your cart</h2>
        {cart.items.length === 0 && <p>Empty</p>}
        {cart.restaurant && <p>{cart.restaurant}</p>}
        {cart.items.map((i) => <div className="line" key={i.dish_id}><span>{i.quantity} × {i.name}</span><span>₹{i.price * i.quantity}</span></div>)}
        <div className="line total"><span>Total</span><span>₹{cart.total}</span></div>
        {order && <><h2>Order #{order.order_id}</h2><p className="status">{order.status.replaceAll("_", " ")}</p></>}
      </aside>
    </div>
  );
}
