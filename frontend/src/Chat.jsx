import { useEffect, useRef, useState } from "react";
import { api, readEvents } from "./api";

// Tool calls in plain English.
const LABELS = {
  search_restaurants: (a) => `Searched ${a.cuisine || "restaurants"}${a.dish ? ` for ${a.dish}` : ""}${a.max_price ? ` under ₹${a.max_price}` : ""}`,
  get_menu: () => "Read the menu",
  add_to_cart: (a) => (a.quantity < 0 ? "Removed from cart" : `Added ${a.quantity || 1} to cart`),
  view_cart: () => "Checked your cart",
  preview_order: () => "Prepared the order preview",
  place_order: () => "Placed the order",
  track_order: (a) => `Checked order #${a.order_id}`,
  cancel_order: (a) => `Cancelled order #${a.order_id}`,
};
const DONE = ["DELIVERED", "CANCELLED"];
// Voice uses the browser's own speech features (Chrome and Edge).
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;

function say(text) {
  speechSynthesis.cancel();
  const speech = new SpeechSynthesisUtterance(text.replaceAll("₹", " rupees "));
  speech.lang = "en-IN";
  speechSynthesis.speak(speech);
}

export default function Chat({ token, onLogout }) {
  const [messages, setMessages] = useState([{ role: "genie", text: "Hi! What would you like to eat?" }]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [steps, setSteps] = useState([]);
  const [waiting, setWaiting] = useState(false);
  const [cart, setCart] = useState({ items: [], total: 0 });
  const [orders, setOrders] = useState({});
  const [typing, setTyping] = useState("");
  const watching = useRef(new Map());
  const end = useRef(null);
  const [voice, setVoice] = useState(false);
  const speak = useRef(false);
  const [link, setLink] = useState("");

  function listen() {
    speechSynthesis.cancel();
    const mic = new Recognition();
    mic.lang = "en-IN";
    mic.onresult = (e) => send(e.results[0][0].transcript.replace(/[.?!]$/, ""));
    mic.onerror = (e) => setMessages((m) => [...m, { role: "genie", text: `Mic problem: ${e.error}` }]);
    mic.start();
  }

  async function share() {
    try {
      const { code } = await (await api("/api/group", { token, method: "POST" })).json();
      setLink(`${location.origin}/?group=${code}`);
    } catch (err) {
      setLink(err.message);
    }
  }

  // While a group order is open, show what friends add.
  useEffect(() => {
    if (!link) return;
    const timer = setInterval(loadCart, 5000);
    return () => clearInterval(timer);
  }, [link]);

  const fail = (err) => err.status === 401 && onLogout();
  const loadCart = () => api("/api/cart", { token }).then((r) => r.json()).then(setCart).catch(fail);
  // One live connection per unfinished order, pushed by the server (SSE).
  function watch(id) {
    if (watching.current.has(id)) return;
    const stop = new AbortController();
    watching.current.set(id, stop);
    fetch(`/api/orders/${id}/stream`, { headers: { Authorization: `Bearer ${token}` }, signal: stop.signal })
      .then((res) => readEvents(res, (_, data) => {
        setOrders((o) => ({ ...o, [data.order_id]: data.status }));
        setMessages((m) => [...m, { role: "status", text: `Order #${data.order_id}: ${data.status.replaceAll("_", " ")}` }]);
      }))
      .catch(() => watching.current.delete(id));
  }

  useEffect(() => {
    loadCart();
    // After a reload, keep tracking orders that are still on the way.
    api("/api/orders", { token }).then((r) => r.json())
      .then((list) => list.filter((o) => !DONE.includes(o.status)).forEach((o) => watch(o.order_id)))
      .catch(fail);
    return () => {
      watching.current.forEach((c) => c.abort());
      watching.current.clear();
    };
  }, []);
  useEffect(() => { end.current?.scrollIntoView(); }, [messages, steps, typing]);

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
        if (name === "token") {
          setTyping((t) => t + data);
          return;
        }
        setTyping("");
        setMessages((m) => [...m, { role: "genie", text: data.reply, trace: [...trace] }]);
        setWaiting(data.awaiting_confirmation);
        if (speak.current) say(data.reply);
        const placed = data.reply.match(/^Order #(\d+) placed/);
        if (placed) watch(Number(placed[1]));
      });
    } catch (err) {
      fail(err);
      setMessages((m) => [...m, { role: "genie", text: err.message }]);
    }
    setSteps([]);
    setTyping("");
    setBusy(false);
    loadCart();
  }

  const Trace = ({ items }) => items.map((t, i) => (
    <div className="step" key={i}>{t.ok ? "✓" : "✗"} {LABELS[t.tool]?.(t.args) || t.tool} <code>{t.tool}</code></div>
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
          {busy && <div className="msg genie"><Trace items={steps} />{typing || "Working…"}</div>}
          <div ref={end} />
        </div>
        {waiting && <div className="row"><button onClick={() => send("yes")}>Yes, order</button><button className="link" onClick={() => send("no")}>No</button></div>}
        <form className="row" onSubmit={(e) => { e.preventDefault(); send(text); }}>
          <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Spicy veg food under ₹300" maxLength={500} />
          {Recognition && <button type="button" title="Speak your order" onClick={listen} disabled={busy}>🎤</button>}
          <button type="button" className="link" title="Read replies aloud"
            onClick={() => { speak.current = !voice; setVoice(!voice); speechSynthesis.cancel(); }}>{voice ? "🔊" : "🔇"}</button>
          <button disabled={busy}>Send</button>
        </form>
      </main>
      <aside className="card">
        <h2>Your cart</h2>
        {cart.items.length === 0 && <p>Empty</p>}
        {cart.restaurant && <p>{cart.restaurant}</p>}
        {cart.items.map((i) => <div className="line" key={i.dish_id}><span>{i.quantity} × {i.name}</span><span>₹{i.price * i.quantity}</span></div>)}
        <div className="line total"><span>Total</span><span>₹{cart.total}</span></div>
        <button onClick={share}>Start group order</button>
        {link && <p className="share">{link}</p>}
        {link && <p>Items friends add appear here. Say "checkout" to review.</p>}
        {Object.entries(orders).reverse().map(([id, status]) => (
          <div className="line" key={id}><span>Order #{id}</span><span className="status">{status.replaceAll("_", " ")}</span></div>
        ))}
      </aside>
    </div>
  );
}
