import type { ChatResponse } from "./types";

const BASE = "/api";

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${path} failed (${res.status}): ${text}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  sendChat: (session_id: string | null, message: string) =>
    post<ChatResponse>("/chat", { session_id, message }),

  selectCar: (session_id: string, car_id: string) =>
    post<ChatResponse>("/select-car", { session_id, car_id }),

  submitBooking: (session_id: string, form: Record<string, string>) =>
    post<ChatResponse>("/booking", { session_id, form }),

  submitPayment: (session_id: string, method: string, amount: number) =>
    post<ChatResponse>("/payment/mock", { session_id, method, amount }),

  refineBudget: (session_id: string, budget_max: number) =>
    post<ChatResponse>("/refine-budget", { session_id, budget_max }),

  health: () => fetch(`${BASE}/health`).then((r) => r.json()),
};
