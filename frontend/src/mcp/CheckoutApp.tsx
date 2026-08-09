import { useState } from "react";
import type { McpApp } from "../types";

interface Props {
  app: McpApp;
  onPay: (method: string, amount: number) => Promise<{ status: "paid" | "failed"; transactionId?: string; reply: string }>;
}

/**
 * MCP App #2 — completely fake checkout. Card number / CVV are masked,
 * client-side only, and are NEVER included in the payload sent to the
 * backend — only `method` and `amount` are submitted (see onPay call below).
 * This makes it structurally impossible for this component to leak card
 * data, independent of anything the backend does.
 *
 * Success/failure is only shown after the backend actually confirms —
 * this never optimistically renders "Payment Successful" before the mock
 * transaction id comes back from /api/payment/mock.
 */
export default function CheckoutApp({ app, onPay }: Props) {
  const methods: string[] = app.payment_methods ?? ["UPI", "Credit Card", "Net Banking"];
  const [method, setMethod] = useState(methods[0]);
  const [cardNumber, setCardNumber] = useState("");
  const [expiry, setExpiry] = useState("");
  const [cvv, setCvv] = useState("");
  const [status, setStatus] = useState<"idle" | "processing" | "paid" | "failed">("idle");
  const [txn, setTxn] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const amount = Number(app.amount ?? 0);

  async function handlePay() {
    setStatus("processing");
    setError(null);
    try {
      const result = await onPay(method, amount);
      if (result.status === "paid") {
        setTxn(result.transactionId ?? null);
        setStatus("paid");
      } else {
        setError(result.reply);
        setStatus("failed");
      }
    } catch (e: any) {
      setError(e.message ?? "Payment failed.");
      setStatus("failed");
    }
  }

  return (
    <div className="mcp-app checkout-app">
      <div className="mcp-app-header">
        <span className="mcp-badge">MCP App · Mock</span>
        <h4>{app.title}</h4>
      </div>
      <p className="mock-notice">{app.mock_notice}</p>

      <div className="checkout-line">
        <span>{app.car_label}</span>
        <span>{app.line_item}</span>
      </div>
      <div className="checkout-total">
        {app.currency} {amount.toLocaleString("en-IN")}
      </div>

      <div className="payment-methods">
        {methods.map((m) => (
          <label key={m} className={`payment-method ${method === m ? "selected" : ""}`}>
            <input
              type="radio"
              name="payment-method"
              checked={method === m}
              onChange={() => setMethod(m)}
              disabled={status === "paid"}
            />
            {m}
          </label>
        ))}
      </div>

      {method === "Credit Card" && (
        <div className="card-fields">
          <label className="form-field">
            Card Number
            <input
              type="text"
              placeholder="•••• •••• •••• ••••"
              value={cardNumber}
              maxLength={19}
              disabled={status === "paid"}
              onChange={(e) => setCardNumber(e.target.value)}
            />
          </label>
          <div className="card-fields-row">
            <label className="form-field">
              Expiry
              <input
                type="text"
                placeholder="MM/YY"
                value={expiry}
                maxLength={5}
                disabled={status === "paid"}
                onChange={(e) => setExpiry(e.target.value)}
              />
            </label>
            <label className="form-field">
              CVV
              <input
                type="password"
                placeholder="•••"
                value={cvv}
                maxLength={4}
                disabled={status === "paid"}
                onChange={(e) => setCvv(e.target.value)}
              />
            </label>
          </div>
          <p className="mock-notice small">
            Card fields are illustrative only — never transmitted; only your
            selected method and amount are sent to complete the mock payment.
          </p>
        </div>
      )}

      {status !== "paid" ? (
        <button className="mcp-submit pay-button" onClick={handlePay} disabled={status === "processing"}>
          {status === "processing" ? "Processing…" : `Pay ${app.currency} ${amount.toLocaleString("en-IN")}`}
        </button>
      ) : (
        <div className="payment-success">
          <div className="success-check">✓ Payment Successful</div>
          <div className="txn-id">Transaction: {txn ?? "MOCK-TXN-UNKNOWN"}</div>
          <div className="success-check">✓ Booking Confirmed</div>
        </div>
      )}
      {status === "failed" && error && <div className="mcp-app-error">{error}</div>}
    </div>
  );
}
