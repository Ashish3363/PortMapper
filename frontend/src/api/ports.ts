import type { PortEntry, PortList, StartResult, StopResult } from "../types";

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, options);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = body?.detail;
    throw new Error(typeof detail === "string" ? detail : `Request failed (${response.status})`);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export function getPorts(): Promise<PortList> {
  return request("/api/ports");
}

/** For requests that change something. The token proves they come from this page. */
async function send<T>(method: "POST" | "DELETE", url: string, body?: object): Promise<T> {
  const { token } = await request<{ token: string }>("/api/session");
  return request(url, {
    method,
    headers: { "Content-Type": "application/json", "X-PortMapper-Token": token },
    body: body && JSON.stringify(body),
  });
}

export function stopPort(entry: PortEntry, force: boolean): Promise<StopResult> {
  const { port, protocol, pid, started, container_id } = entry;
  return send("POST", "/api/stop", { port, protocol, pid, started, container_id, force });
}

export function startStopped(id: string): Promise<StartResult> {
  return send("POST", `/api/history/${id}/start`);
}

export function removeStopped(id: string): Promise<void> {
  return send("DELETE", `/api/history/${id}`);
}
