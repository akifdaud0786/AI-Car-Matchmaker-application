import type { ChatTurn } from "../types";
import A2UIRenderer from "../a2ui/A2UIRenderer";
import BookingFormApp from "../mcp/BookingFormApp";
import CheckoutApp from "../mcp/CheckoutApp";

interface Props {
  turn: ChatTurn;
  onSelectCar?: (carId: string) => void;
  onBookingSubmit?: (form: Record<string, string>) => void;
  onPay?: (method: string, amount: number) => Promise<{ status: "paid" | "failed"; transactionId?: string; reply: string }>;
  onSend?: (message: string) => void;
  onRefineBudget?: (value: number) => Promise<void> | void;
}

export default function ChatMessage({ turn, onSelectCar, onBookingSubmit, onPay, onSend, onRefineBudget }: Props) {
  const isUser = turn.role === "user";
  return (
    <div className={`chat-message ${isUser ? "chat-message--user" : "chat-message--assistant"}`}>
      {!isUser && <div className="avatar">🚗</div>}
      <div className="chat-message-content stage-transition">
        <div className="bubble">{turn.content}</div>

        {turn.uiBlocks?.map((block, i) => (
          <A2UIRenderer key={i} block={block} onSelectCar={onSelectCar} onSend={onSend} onRefineBudget={onRefineBudget} />
        ))}

        {turn.mcpApp?.mcp_app === "booking_form" && onBookingSubmit && (
          <BookingFormApp app={turn.mcpApp} onSubmit={onBookingSubmit} />
        )}
        {turn.mcpApp?.mcp_app === "checkout" && onPay && (
          <CheckoutApp app={turn.mcpApp} onPay={onPay} />
        )}
        {turn.mcpApp?.mcp_app === "error" && (
          <div className="mcp-app-error">{turn.mcpApp.message}</div>
        )}
      </div>
    </div>
  );
}
