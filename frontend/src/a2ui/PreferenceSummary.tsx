interface Field {
  label: string;
  value: string;
}

interface Props {
  title: string;
  fields: Field[];
}

export default function PreferenceSummary({ title, fields }: Props) {
  if (!fields.length) return null;
  return (
    <div className="a2ui-card preference-summary">
      <div className="a2ui-card-title">{title}</div>
      <dl className="preference-grid">
        {fields.map((f, i) => (
          <div className="preference-row" key={i}>
            <dt>{f.label}</dt>
            <dd>{f.value}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
