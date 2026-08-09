interface Field {
  label: string;
  value: string;
}

interface Props {
  title: string;
  run_id?: string;
  fields: Field[];
}

export default function DebugPanel({ title, run_id, fields }: Props) {
  return (
    <details className="a2ui-card debug-panel">
      <summary className="a2ui-card-title debug-panel-summary">
        {title}
        {run_id && <span className="debug-run-id">{run_id}</span>}
      </summary>
      <div className="debug-fields">
        {fields.map((f) => (
          <div className="debug-field" key={f.label}>
            <span className="debug-field-label">{f.label}</span>
            <span className="debug-field-value">{f.value}</span>
          </div>
        ))}
      </div>
    </details>
  );
}
