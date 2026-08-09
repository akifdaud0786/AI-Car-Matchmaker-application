import { useEffect, useRef, useState } from "react";
import type { BudgetSliderPayload } from "../types";

interface Props extends BudgetSliderPayload {
  onRefine?: (value: number) => Promise<void> | void;
}

function formatAmount(n: number): string {
  return n.toLocaleString("en-IN");
}

export default function BudgetSlider({ title, min, max, step, value, currency, unit, onRefine }: Props) {
  const [localValue, setLocalValue] = useState(value);
  const [refining, setRefining] = useState(false);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Keep the slider in sync if the backend sends a fresh value (e.g. after
  // a follow-up chip changed the budget through the chat path instead).
  useEffect(() => {
    setLocalValue(value);
  }, [value]);

  useEffect(() => {
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, []);

  function handleChange(e: React.ChangeEvent<HTMLInputElement>) {
    const next = Number(e.target.value);
    setLocalValue(next);
    if (!onRefine) return;
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      setRefining(true);
      try {
        await onRefine(next);
      } finally {
        setRefining(false);
      }
    }, 450);
  }

  return (
    <div className="a2ui-card budget-slider">
      <div className="a2ui-card-title budget-slider-title">
        <span>{title}</span>
        {refining && <span className="budget-slider-status">Re-ranking…</span>}
      </div>
      <div className="budget-slider-value">
        {currency} {formatAmount(localValue)}
        {unit}
      </div>
      <input
        type="range"
        className="budget-slider-input"
        min={min}
        max={max}
        step={step}
        value={localValue}
        onChange={handleChange}
        aria-label={title}
        aria-valuetext={`${currency} ${formatAmount(localValue)}${unit ?? ""}`}
      />
      <div className="budget-slider-bounds">
        <span>
          {currency} {formatAmount(min)}
          {unit}
        </span>
        <span>
          {currency} {formatAmount(max)}
          {unit}
        </span>
      </div>
    </div>
  );
}
