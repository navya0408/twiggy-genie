import { useState } from "react";
import { createRoot } from "react-dom/client";
import Chat from "./Chat";
import Group from "./Group";
import Login from "./Login";
import "./style.css";

function App() {
  const [token, setToken] = useState(localStorage.getItem("token"));
  const save = (t) => {
    t ? localStorage.setItem("token", t) : localStorage.removeItem("token");
    setToken(t);
  };
  return token ? <Chat token={token} onLogout={() => save(null)} /> : <Login onToken={save} />;
}

const group = new URLSearchParams(location.search).get("group");
createRoot(document.getElementById("root")).render(group ? <Group code={group} /> : <App />);
