import { useRef, useState, useEffect } from "react";
import type { ChatTurn } from "../types";
import { api } from "../api";
import ChatMessage from "./ChatMessage";
import ChatInput from "./ChatInput";

const WELCOME: ChatTurn = {
  role: "assistant",
  content:
    "Hi! I'm your AI Car Matchmaker. Tell me what you're looking for — " +
    "e.g. \"I want to rent a premium SUV for a family trip in Delhi, 5 people, " +
    "₹7,000/day, Aug 20–23, automatic.\"",
};

export default function ChatWindow() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([WELCOME]);
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [turns]);

  async function handleSend(message: string) {
    if (busy) return;
    setTurns((t) => [...t, { role: "user", content: message }]);
    setBusy(true);
    try {
      const resp = await api.sendChat(sessionId, message);
      setSessionId(resp.session_id);
      setTurns((t) => [
        ...t,
        { role: "assistant", content: resp.reply, uiBlocks: resp.ui_blocks, mcpApp: resp.mcp_app },
      ]);
    } catch (e: any) {
      setTurns((t) => [...t, { role: "assistant", content: `Something went wrong: ${e.message}` }]);
    } finally {
      setBusy(false);
    }
  }

  async function handleSelectCar(carId: string) {
    if (!sessionId) return;
    setBusy(true);
    try {
      const resp = await api.selectCar(sessionId, carId);
      setTurns((t) => [
        ...t,
        { role: "assistant", content: resp.reply, uiBlocks: resp.ui_blocks, mcpApp: resp.mcp_app },
      ]);
    } catch (e: any) {
      setTurns((t) => [...t, { role: "assistant", content: `Something went wrong: ${e.message}` }]);
    } finally {
      setBusy(false);
    }
  }

  async function handleBookingSubmit(form: Record<string, string>) {
    if (!sessionId) return;
    setBusy(true);
    try {
      const resp = await api.submitBooking(sessionId, form);
      setTurns((t) => [
        ...t,
        { role: "assistant", content: resp.reply, uiBlocks: resp.ui_blocks, mcpApp: resp.mcp_app },
      ]);
    } catch (e: any) {
      setTurns((t) => [...t, { role: "assistant", content: `Booking failed: ${e.message}` }]);
    } finally {
      setBusy(false);
    }
  }

  async function handlePay(method: string, amount: number) {
    if (!sessionId) throw new Error("No active session.");
    setBusy(true);
    try {
      const resp = await api.submitPayment(sessionId, method, amount);
      setTurns((t) => [...t, { role: "assistant", content: resp.reply }]);
      return {
        status: (resp.payment_status ?? "failed") as "paid" | "failed",
        transactionId: resp.transaction_id ?? undefined,
        reply: resp.reply,
      };
    } finally {
      setBusy(false);
    }
  }

  // A slider drag is a *live update* to the existing recommendation, not a
  // new chat message — so this replaces the ui_blocks on the most recent
  // assistant turn that has any, rather than appending a new turn (which
  // would flood the transcript on every drag/debounce tick).
  async function handleRefineBudget(budgetMax: number) {
    if (!sessionId) return;
    try {
      const resp = await api.refineBudget(sessionId, budgetMax);
      if (!resp.ui_blocks?.length) return;
      setTurns((t) => {
        const copy = [...t];
        for (let i = copy.length - 1; i >= 0; i--) {
          if (copy[i].role === "assistant" && copy[i].uiBlocks?.length) {
            copy[i] = { ...copy[i], uiBlocks: resp.ui_blocks };
            break;
          }
        }
        return copy;
      });
    } catch (e) {
      // A failed live-update shouldn't disrupt the chat — the slider will
      // simply retry on the next drag.
      console.error("Budget refine failed:", e);
    }
  }

  return (
    <div className="chat-window">
      <header className="chat-header">
        <div className="brand">🚗 AI Car Matchmaker</div>
        <div className="tagline">Buy or rent — matched to you</div>
      </header>
      <div className="chat-transcript" ref={scrollRef}>
        {turns.map((turn, i) => (
          <ChatMessage
            key={i}
            turn={turn}
            onSelectCar={handleSelectCar}
            onBookingSubmit={handleBookingSubmit}
            onPay={handlePay}
            onSend={handleSend}
            onRefineBudget={handleRefineBudget}
          />
        ))}
        {busy && (
          <div className="typing-indicator">
            <span className="avatar">🚗</span>
            <div className="typing-dots">
              <span />
              <span />
              <span />
            </div>
            <span className="typing-label">Matchmaker is thinking…</span>
          </div>
        )}
      </div>
      <ChatInput onSend={handleSend} disabled={busy} />
    </div>
  );
}
