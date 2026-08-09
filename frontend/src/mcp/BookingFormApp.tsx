import { useState } from "react";
import type { McpApp } from "../types";

interface FormFieldSpec {
  name: string;
  label: string;
  type: string;
  required: boolean;
  default?: string;
}

interface Props {
  app: McpApp;
  onSubmit: (form: Record<string, string>) => void;
}

/**
 * MCP App #1 — renders entirely inline in the chat transcript (never a
 * redirect). Field set is server-driven (rent vs buy) via `app.fields`.
 */
export default function BookingFormApp({ app, onSubmit }: Props) {
  const fields: FormFieldSpec[] = app.fields ?? [];
  const [values, setValues] = useState<Record<string, string>>(() => {
    const initial: Record<string, string> = {};
    for (const f of fields) initial[f.name] = f.default ?? "";
    return initial;
  });
  const [errors, setErrors] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);

  function validate(): string | null {
    for (const f of fields) {
      if (f.required && !values[f.name]?.trim()) {
        return `${f.label} is required.`;
      }
    }
    if (values.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) {
      return "Please enter a valid email address.";
    }
    if (values.pickup_date && values.return_date && values.return_date <= values.pickup_date) {
      return "Return date must be after pickup date.";
    }
    return null;
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const err = validate();
    if (err) {
      setErrors(err);
      return;
    }
    setErrors(null);
    setSubmitted(true);
    onSubmit(values);
  }

  return (
    <div className="mcp-app booking-form">
      <div className="mcp-app-header">
        <span className="mcp-badge">MCP App</span>
        <h4>{app.title}</h4>
      </div>
      <div className="booking-car-summary">
        {app.car?.label} — ₹{Number(app.car?.price ?? 0).toLocaleString("en-IN")}
      </div>
      <form onSubmit={handleSubmit}>
        {fields.map((f) => (
          <label className="form-field" key={f.name}>
            {f.label}
            {f.required && <span className="required-mark">*</span>}
            <input
              type={f.type === "email" ? "email" : f.type === "date" ? "date" : f.type === "tel" ? "tel" : "text"}
              value={values[f.name] ?? ""}
              disabled={submitted}
              onChange={(e) => setValues((v) => ({ ...v, [f.name]: e.target.value }))}
            />
          </label>
        ))}
        {errors && <div className="form-error">{errors}</div>}
        <button type="submit" className="mcp-submit" disabled={submitted}>
          {submitted ? "Submitted ✓" : "Continue to Payment"}
        </button>
      </form>
    </div>
  );
}
