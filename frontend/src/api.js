export async function api(path, { token, body, method } = {}) {
  const res = await fetch(path, {
    method: method || (body ? "POST" : "GET"),
    headers: { "Content-Type": "application/json", ...(token && { Authorization: `Bearer ${token}` }) },
    body: body && JSON.stringify(body),
  });
  if (!res.ok) {
    const { detail } = await res.json().catch(() => ({}));
    const error = new Error(Array.isArray(detail) ? detail.map((d) => d.msg).join(", ") : detail || "Request failed");
    error.status = res.status;
    throw error;
  }
  return res;
}

// Reads server-sent events. fetch is used because EventSource cannot send a token.
export async function readEvents(res, onEvent) {
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return;
    const parts = (buffer + value).split("\n\n");
    buffer = parts.pop();
    for (const part of parts) {
      const [name, data] = part.split("\n");
      onEvent(name.slice(7), JSON.parse(data.slice(6)));
    }
  }
}
