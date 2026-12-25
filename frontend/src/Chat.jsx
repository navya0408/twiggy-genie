import { useEffect, useRef, useState } from "react";
import { api, readEvents } from "./api";
import Orders from "./Orders";
import Profile from "./Profile";
import Icon from "./Icon";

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
  const [view, setView] = useState("chat");
  const [me, setMe] = useState(null);
  const [preview, setPreview] = useState(false);
  const watching = useRef(new Map());
  const end = useRef(null);
  const [voice, setVoice] = useState(false);
  const speak = useRef(false);
  const [listening, setListening] = useState(false);
  const [link, setLink] = useState("");
  const [copied, setCopied] = useState(false);
  const linkBox = useRef(null);
  const isUrl = link.startsWith("http");

  async function copy() {
    try {
      await navigator.clipboard.writeText(link);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      linkBox.current.select(); // copying was blocked: select it for Ctrl+C
    }
  }

  function listen() {
    speechSynthesis.cancel();
    const mic = new Recognition();
    mic.lang = "en-IN";
    mic.onstart = () => setListening(true);
    mic.onend = () => setListening(false); // also runs after an error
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
    if (!isUrl) return;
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
        setMessages((m) => [...m, { role: "status", status: data.status, text: `Order #${data.order_id}: ${data.status.replaceAll("_", " ")}` }]);
      }))
      .catch(() => watching.current.delete(id));
  }

  useEffect(() => {
    if (view === "chat") api("/api/profile", { token }).then((r) => r.json()).then(setMe).catch(fail);
  }, [view]);

  async function changeQty(dish_id, quantity) {
    try {
      await api("/api/cart", { token, body: { dish_id, quantity } });
    } catch (err) {
      setMessages((m) => [...m, { role: "genie", text: err.message }]);
    }
    setWaiting(false); // the old preview no longer matches the cart
    await loadCart();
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
        setPreview(false); // opens only from the "Review order" button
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
    <div className="step" key={i}><b>{i + 1}</b><span>{t.tool}</span><em>{LABELS[t.tool]?.(t.args)}</em><i className={t.ok ? "ok" : "bad"}>{t.ok ? "✓" : "✗"}</i></div>
  ));
  const hour = new Date().getHours();
  const hello = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  const CARDS = [["flame", "Spicy Food", "Under ₹300", "Spicy food under 300"], ["leaf", "Healthy Meals", "Light options", "Healthy"],
    ["bowl", "South Indian", "Tiffins and more", "South Indian"], ["bolt", "Quick Delivery", "Within 30 min", "Food that arrives in 30 minutes"]];
  const toggleVoice = () => { speak.current = !voice; setVoice(!voice); speechSynthesis.cancel(); };

  return (
    <div className="shell">
      <nav className="side">
        <div className="brand"><span className="logo">T</span><strong>Twiggy Genie</strong></div>
        {[["chat", "chat", "AI Chat"], ["orders", "bag", "My Orders"], ["profile", "user", "Profile"]].map(([v, icon, label]) => (
          <button key={v} className={view === v ? "nav on" : "nav"} onClick={() => setView(v)}><Icon name={icon} />{label}</button>
        ))}
        {Recognition && <div className="promo"><strong>Craving something?</strong><small>Try voice ordering</small>
          <button className="round" aria-label="Voice order" onClick={() => { setView("chat"); listen(); }}><Icon name="mic" /></button></div>}
        <button className="nav out" onClick={onLogout}>Log out</button>
      </nav>

      <main>
        {view === "orders" && <Orders token={token} onFail={fail} />}
        {view === "profile" && <Profile token={token} onFail={fail} />}
        {view === "chat" && <>
          <header>
            <div><h1>{hello}{me && `, ${me.name || me.email.split("@")[0]}`}!</h1><small>What are you craving today?</small></div>
            {me && <div className="chips"><span className="badge green">{me.diet}</span>
              {me.allergens.map((a) => <span className="badge" key={a}>{a.replace("_", " ")}-free</span>)}
              <span className="badge">₹{me.budget} budget</span><span className="badge">{me.city}</span></div>}
          </header>
          <div className="cards">
            {CARDS.map(([icon, title, sub, message]) => (
              <button key={title} className="quick" onClick={() => send(message)} disabled={busy}>
                <Icon name={icon} size={26} /><span><strong>{title}</strong><small>{sub}</small></span>
              </button>
            ))}
          </div>
          <div className="messages">
            {messages.map((m, i) => (
              <div key={i} className={`msg ${m.role} ${m.status === "CANCELLED" ? "cancelled" : ""}`}>
                {m.trace?.length > 0 && <details><summary>{m.trace.length} steps completed</summary><Trace items={m.trace} /></details>}
                {m.text}
              </div>
            ))}
            {busy && <div className="msg genie working"><strong>Twiggy AI is finding your food…</strong><Trace items={steps} />{typing}</div>}
            <div ref={end} />
          </div>
          {waiting && <div className="row"><button onClick={() => setPreview(true)}>Review order</button></div>}
          <form className="row" onSubmit={(e) => { e.preventDefault(); send(text); }}>
            <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Tell me what you want to eat…" maxLength={500} />
            {Recognition && <button type="button" className={listening ? "icon on" : "icon"} aria-label="Speak your order" onClick={listen} disabled={busy || listening}><Icon name="mic" /></button>}
            <button type="button" className={voice ? "icon on" : "icon"} aria-label="Read replies aloud" onClick={toggleVoice}><Icon name={voice ? "sound" : "mute"} /></button>
            <button disabled={busy} aria-label="Send"><Icon name="send" /></button>
          </form>
        </>}
      </main>

      <aside>
        <div className="line"><h2>Your Cart ({cart.items.length})</h2>
          {cart.items.length > 0 && <button className="link" onClick={async () => { for (const i of cart.items) await changeQty(i.dish_id, -i.quantity); }}>Clear</button>}</div>
        {cart.items.length === 0 && <p className="muted">Your cart is empty</p>}
        {cart.restaurant && <small>{cart.restaurant}</small>}
        {cart.items.map((i) => (
          <div className="item" key={i.dish_id}>
            <div className="line"><strong>{i.name}</strong><strong>₹{i.price * i.quantity}</strong></div>
            {i.note && <small>{i.note}</small>}
            <div className="qty"><button aria-label="Less" onClick={() => changeQty(i.dish_id, -1)}>−</button>{i.quantity}<button aria-label="More" onClick={() => changeQty(i.dish_id, 1)}>+</button></div>
          </div>
        ))}
        <div className="line total"><span>Total</span><span>₹{cart.total}</span></div>
        {cart.items.length > 0 && <>
          <p className={cart.over_budget ? "notice warn" : "notice"}>{cart.over_budget ? "Above your budget" : "Within your budget"}</p>
          <p className="notice">Estimated arrival: {cart.eta_minutes} min</p>
          <button className="wide" disabled={busy} onClick={() => { setView("chat"); send("checkout"); }}>Preview Order</button>
        </>}
        <button className="wide ghost" onClick={share}>Start group order</button>
        {isUrl && <>
          <div className="copybox"><input ref={linkBox} readOnly value={link} aria-label="Group order link" onFocus={(e) => e.target.select()} />
            <button className={copied ? "icon on" : "icon"} aria-label="Copy link" onClick={copy}><Icon name={copied ? "tick" : "copy"} /></button></div>
          <small>{copied ? "Link copied" : "Share it with friends."}</small>
        </>}
        {link && !isUrl && <p className="muted">{link}</p>}
        {Object.entries(orders).reverse().map(([id, status]) => (
          <div className="line" key={id}><span>Order #{id}</span><span className={status === "CANCELLED" ? "error" : "status"}>{status.replaceAll("_", " ")}</span></div>
        ))}
      </aside>

      {preview && waiting && (
        <div className="overlay" onClick={() => setPreview(false)}>
          <div className="modal" role="dialog" aria-label="Order preview" onClick={(e) => e.stopPropagation()}>
            <h2>Order Preview</h2>
            <small>Nothing has been placed yet.</small>
            {cart.items.map((i) => <div className="line" key={i.dish_id}><span>{i.name} × {i.quantity}{i.note && <><br /><small>{i.note}</small></>}</span><span>₹{i.price * i.quantity}</span></div>)}
            <div className="line total"><span>Total</span><span>₹{cart.total}</span></div>
            <div className="line"><span>Delivery estimate</span><span>{cart.eta_minutes} min</span></div>
            <p className="notice">Your diet and allergy checks passed</p>
            {cart.total > 2000 && <p className="notice warn">Large order above ₹2,000: you will be asked twice.</p>}
            <button className="wide" onClick={() => { setPreview(false); send("yes"); }}>Yes, Place My Order</button>
            <button className="wide ghost" onClick={() => setPreview(false)}>Modify Order</button>
          </div>
        </div>
      )}
    </div>
  );
}
