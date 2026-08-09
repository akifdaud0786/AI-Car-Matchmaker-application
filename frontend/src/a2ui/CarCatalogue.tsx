import { useState } from "react";
import type { CarCard } from "../types";

interface Props {
  cars: CarCard[];
  onSelectCar?: (carId: string) => void;
}

function categorySlug(category: string): string {
  return category.toLowerCase().replace(/\s+/g, "-");
}

function initials(brand: string, model: string): string {
  return `${brand[0] ?? ""}${model[0] ?? ""}`;
}

export default function CarCatalogue({ cars, onSelectCar }: Props) {
  const [expanded, setExpanded] = useState<string | null>(null);

  if (!cars?.length) {
    return <div className="a2ui-card empty-state">No matching vehicles found — try widening your budget or category.</div>;
  }

  // Defensive top-3 cap even though the backend already limits the payload —
  // keeps the "short, high-trust list" promise even if a future caller sends more.
  const topCars = cars.slice(0, 3);
  const topPick = topCars.find((c) => c.is_top_pick) ?? topCars[0];

  return (
    <div className="car-catalogue-wrap stage-transition">
      {topPick && (
        <div className="sticky-rec-bar">
          <div className="sticky-rec-bar-info">
            <span className="sticky-rec-bar-name">
              🏆 {topPick.brand} {topPick.model}
            </span>
            <span className="sticky-rec-bar-price">₹{topPick.price.toLocaleString("en-IN")}</span>
          </div>
          <button
            className="sticky-rec-bar-cta"
            disabled={!topPick.available}
            onClick={() => onSelectCar?.(topPick.car_id)}
          >
            Select best match
          </button>
        </div>
      )}

      <div className="car-catalogue">
        {topCars.map((car) => {
          const isOpen = expanded === car.car_id;
          return (
            <div className={`car-card ${car.is_top_pick ? "car-card--top-pick" : ""}`} key={car.car_id}>
              {car.is_top_pick && <div className="top-pick-ribbon">Best match</div>}
              <div className={`car-card-image car-card-image--${categorySlug(car.category)}`} aria-hidden="true">
                <span>{initials(car.brand, car.model)}</span>
              </div>
              <div className="car-card-body">
                <div className="car-card-header">
                  <h4>
                    {car.brand} {car.model}{" "}
                    <span className="car-year">{car.year}</span>
                  </h4>
                  <span className="match-score">{car.match_score}% match</span>
                </div>
                <div className="car-meta">
                  <span>{car.category}</span>
                  <span>★ {car.rating.toFixed(1)}</span>
                  <span>{car.available ? "Available" : "Unavailable"}</span>
                </div>
                <div className="car-price-block">
                  <div className="car-price">₹{car.price.toLocaleString("en-IN")}</div>
                  <div className="car-price-sub">{car.price_label ?? "Ex-showroom"}</div>
                  {(car.rental_price_per_day || car.booking_amount) && (
                    <div className="car-price-rows">
                      {car.rental_price_per_day ? (
                        <div className="car-price-row">
                          <span className="car-price-row-label">Rental/day</span>
                          <span className="car-price-row-value">
                            ₹{car.rental_price_per_day.toLocaleString("en-IN")}
                          </span>
                        </div>
                      ) : null}
                      {car.booking_amount ? (
                        <div className="car-price-row">
                          <span className="car-price-row-label">Booking amount</span>
                          <span className="car-price-row-value">
                            ₹{car.booking_amount.toLocaleString("en-IN")}
                          </span>
                        </div>
                      ) : null}
                    </div>
                  )}
                </div>

                {car.badges && car.badges.length > 0 && (
                  <div className="car-badges">
                    {car.badges.map((b) => (
                      <span className="badge-pill" key={b}>
                        {b}
                      </span>
                    ))}
                  </div>
                )}

                <div className="car-features">
                  {car.features.slice(0, 4).map((f) => (
                    <span className="feature-pill" key={f}>
                      {f}
                    </span>
                  ))}
                </div>

                <div className="why-card">
                  <div className="why-card-head">
                    <span className="why-card-title">Why this car?</span>
                    {car.confidence && <span className="confidence-pill">{car.confidence}</span>}
                  </div>
                  <p className="why-it-matches">{car.why_it_matches}</p>

                  {(car.pros?.length || car.cons?.length) ? (
                    <div className="pros-cons">
                      {car.pros && car.pros.length > 0 && (
                        <div className="pros-cons-col">
                          <span className="pros-cons-label pros-cons-label--pros">Pros</span>
                          <ul className="pros-cons-list">
                            {car.pros.map((p) => (
                              <li key={p}>{p}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      {car.cons && car.cons.length > 0 && (
                        <div className="pros-cons-col">
                          <span className="pros-cons-label pros-cons-label--cons">Cons</span>
                          <ul className="pros-cons-list">
                            {car.cons.map((c) => (
                              <li key={c}>{c}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  ) : null}

                  {car.score_breakdown && car.score_breakdown.length > 0 && (
                    <>
                      <button
                        className="breakdown-toggle"
                        onClick={() => setExpanded(isOpen ? null : car.car_id)}
                        type="button"
                      >
                        {isOpen ? "Hide score breakdown ▲" : "Show score breakdown ▼"}
                      </button>
                      {isOpen && (
                        <div className="score-breakdown">
                          {car.score_breakdown.map((row) => (
                            <div className="score-row" key={row.label}>
                              <span className="score-row-label">{row.label}</span>
                              <div className="score-bar-track">
                                <div
                                  className={`score-bar-fill score-bar-fill--${row.band}`}
                                  style={{ width: `${row.percentage}%` }}
                                />
                              </div>
                              <span className={`score-row-value score-row-value--${row.band}`}>
                                {row.percentage}%
                              </span>
                              {row.reason && <span className="score-row-reason">↳ {row.reason}</span>}
                            </div>
                          ))}
                          <div className="score-row score-row--total">
                            <span className="score-row-label">Total match</span>
                            <span className="score-row-value">{car.match_score}%</span>
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </div>

                <button
                  className="select-button"
                  disabled={!car.available}
                  onClick={() => onSelectCar?.(car.car_id)}
                >
                  {car.available ? "Select this car" : "Unavailable"}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
