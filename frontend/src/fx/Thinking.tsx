import { useEffect, useState } from "react";
import type { Sources } from "../api";
import { Icon } from "../Icon";

const PHASES = ["Reading your question", "Looking up policy and records", "Preparing the answer"];

/** Shown until the server replies. The wording describes the work in general: the stream carries
    no step-by-step progress, so nothing is ticked off here. The timer is real. */
export function Thinking() {
  const [tenths, setTenths] = useState(0);
  useEffect(() => {
    const started = performance.now();
    const timer = window.setInterval(
      () => setTenths(Math.floor((performance.now() - started) / 100)),
      100,
    );
    return () => window.clearInterval(timer);
  }, []);
  const phase = PHASES[Math.min(PHASES.length - 1, Math.floor(tenths / 16))];

  return (
    <div className="thinking">
      <div className="thinking-head">
        <span className="orb" aria-hidden="true">
          <i />
          <i />
        </span>
        <span className="thinking-label" key={phase} role="status">
          {phase}
        </span>
        <span className="thinking-time" aria-hidden="true">
          {(tenths / 10).toFixed(1)}s
        </span>
      </div>
      <div className="skeleton" aria-hidden="true">
        <i />
        <i />
        <i />
      </div>
    </div>
  );
}

/** What the server actually did, taken from the sources it sent back. */
export function Trace({ sources, writing }: { sources: Sources; writing: boolean }) {
  const found = sources.citations?.length ?? 0;
  const steps = [
    found > 0 ? `${found} handbook passage${found === 1 ? "" : "s"} retrieved` : "",
    sources.sql !== undefined && !sources.blocked ? "Read-only query run" : "",
  ].filter(Boolean);
  if (steps.length === 0 && !writing) return null;
  return (
    <ul className="steps">
      {steps.map((step) => (
        <li key={step}>
          <Icon name="check" size={12} /> {step}
        </li>
      ))}
      {writing && (
        <li className="live">
          <span className="pulse" /> Writing the answer
        </li>
      )}
    </ul>
  );
}
