import { useState } from "react";

interface ComparisonCar {
  car_id: string;
  label: string;
  price: number;
  rental_price_per_day: number;
  mileage: string;
  transmission: string;
  maintenance: string;
  rating: number;
  match_score: number;
  features: string[];
  agent_pick?: boolean;
  why_not?: string | null;
}

interface Props {
  cars: ComparisonCar[];
}

export default function ComparisonTable({ cars }: Props) {
  const [open, setOpen] = useState(false);
  const [showMore, setShowMore] = useState(false);

  if (!cars?.length) return null;

  return (
    <details className="a2ui-card comparison-table" open={open} onToggle={(e) => setOpen((e.target as HTMLDetailsElement).open)}>
      <summary className="a2ui-card-title comparison-table-header">
        Compare Vehicles
        <span className="comparison-toggle-hint">{open ? "Hide ▲" : "Show ▼"}</span>
      </summary>

      <div className="comparison-table-scroll">
      <table>
        <thead>
          <tr>
            <th></th>
            {cars.map((c) => (
              <th key={c.car_id}>
                {c.label}
                {c.agent_pick && <span className="agent-pick-badge">Agent pick</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Price</td>
            {cars.map((c) => (
              <td key={c.car_id} data-label="Price" className={c.agent_pick ? "comparison-cell--pick" : ""}>
                ₹{c.price.toLocaleString("en-IN")}
              </td>
            ))}
          </tr>
          <tr>
            <td>Mileage</td>
            {cars.map((c) => (
              <td key={c.car_id} data-label="Mileage" className={c.agent_pick ? "comparison-cell--pick" : ""}>
                {c.mileage}
              </td>
            ))}
          </tr>
          <tr>
            <td>Transmission</td>
            {cars.map((c) => (
              <td key={c.car_id} data-label="Transmission" className={c.agent_pick ? "comparison-cell--pick" : ""}>
                {c.transmission}
              </td>
            ))}
          </tr>
          <tr>
            <td>Maintenance</td>
            {cars.map((c) => (
              <td key={c.car_id} data-label="Maintenance" className={c.agent_pick ? "comparison-cell--pick" : ""}>
                {c.maintenance}
              </td>
            ))}
          </tr>
          <tr className="comparison-why-not-row">
            <td>Why not this one?</td>
            {cars.map((c) => (
              <td key={c.car_id} data-label="Why not this one?" className={c.agent_pick ? "comparison-cell--pick" : "comparison-cell--why-not"}>
                {c.agent_pick ? "This is the top pick." : c.why_not ?? "—"}
              </td>
            ))}
          </tr>

          {showMore && (
            <>
              <tr className="comparison-more-row">
                <td>Match</td>
                {cars.map((c) => (
                  <td key={c.car_id} data-label="Match" className={c.agent_pick ? "comparison-cell--pick" : ""}>
                    {c.match_score}%
                  </td>
                ))}
              </tr>
              <tr className="comparison-more-row">
                <td>Rating</td>
                {cars.map((c) => (
                  <td key={c.car_id} data-label="Rating" className={c.agent_pick ? "comparison-cell--pick" : ""}>
                    ★ {c.rating}
                  </td>
                ))}
              </tr>
              <tr className="comparison-more-row">
                <td>Rental/day</td>
                {cars.map((c) => (
                  <td key={c.car_id} data-label="Rental/day" className={c.agent_pick ? "comparison-cell--pick" : ""}>
                    ₹{c.rental_price_per_day.toLocaleString("en-IN")}
                  </td>
                ))}
              </tr>
              <tr className="comparison-more-row">
                <td>Features</td>
                {cars.map((c) => (
                  <td key={c.car_id} data-label="Features" className={c.agent_pick ? "comparison-cell--pick" : ""}>
                    {c.features.slice(0, 3).join(", ")}
                  </td>
                ))}
              </tr>
            </>
          )}
        </tbody>
      </table>
      </div>

      <button className="more-details-toggle" type="button" onClick={() => setShowMore((v) => !v)}>
        {showMore ? "Hide more details ▲" : "Show more details ▼"}
      </button>
    </details>
  );
}
