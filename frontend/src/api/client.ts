const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

export async function postJSON<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Request failed: ${res.status}`);
  return res.json();
}

// export async function getJSON<T>(path: string): Promise<T> {
//   const res = await fetch(`${API_BASE}${path}`);
//   if (!res.ok) throw new Error(`Request failed: ${res.status}`);
//   return res.json();
// }

export async function getJSON<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    let msg = `Request failed: ${res.status}`;
    try {
      const j = await res.json();
      msg = j?.detail || j?.message || msg;
      
    } catch {
      throw new Error(msg);
    }
  }
  return res.json();
}
