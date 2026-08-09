interface Chip {
  label: string;
  message: string;
}

interface Props {
  chips: Chip[];
  onSend?: (message: string) => void;
}

export default function FollowUpChips({ chips, onSend }: Props) {
  if (!chips?.length || !onSend) return null;
  return (
    <div className="follow-up-chips">
      {chips.map((c) => (
        <button key={c.label} className="follow-up-chip" onClick={() => onSend(c.message)}>
          {c.label}
        </button>
      ))}
    </div>
  );
}
