interface Step {
  label: string;
  status: "done" | "active" | "pending";
  detail?: string;
}

interface Props {
  title: string;
  steps: Step[];
}

const ICON: Record<Step["status"], string> = {
  done: "✓",
  active: "●",
  pending: "○",
};

export default function ProgressTracker({ title, steps }: Props) {
  return (
    <div className="a2ui-card progress-tracker">
      <div className="a2ui-card-title">{title}</div>
      <ul className="progress-steps">
        {steps.map((s, i) => (
          <li key={i} className={`progress-step progress-step--${s.status}`}>
            <span className="progress-icon">{ICON[s.status]}</span>
            <div className="progress-step-text">
              <span>{s.label}</span>
              {s.detail && s.status !== "pending" && (
                <span className="progress-step-detail">{s.detail}</span>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
