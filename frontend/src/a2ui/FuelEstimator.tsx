import type { FuelEstimatorPayload } from "../types";

export default function FuelEstimator({ title, note, cars }: FuelEstimatorPayload) {
  if (!cars?.length) return null;

  return (
    <div className="a2ui-card fuel-estimator">
      <div className="a2ui-card-title">⛽ {title}</div>
      <p className="fuel-estimator-note">{note}</p>
      <div className="fuel-estimator-rows">
        {cars.map((c) => (
          <div className="fuel-estimator-row" key={c.car_id}>
            <span className="fuel-estimator-label">{c.label}</span>
            <span className="fuel-estimator-cost">₹{c.monthly_cost.toLocaleString("en-IN")}/mo</span>
            <span
              className={`fuel-estimator-delta ${
                c.cheaper_than_average ? "fuel-estimator-delta--good" : "fuel-estimator-delta--bad"
              }`}
            >
              {c.cheaper_than_average ? "▼" : "▲"} ₹{c.vs_average.toLocaleString("en-IN")}{" "}
              {c.cheaper_than_average ? "cheaper" : "pricier"} than shortlist avg
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
