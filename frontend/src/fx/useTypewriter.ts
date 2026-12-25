import { useEffect, useState } from "react";

/** Types and erases each phrase in turn. Stays on the first one under reduced motion. */
export function useTypewriter(phrases: readonly string[]): string {
  const [still] = useState(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [state, setState] = useState({ phrase: 0, length: 0, erasing: false });
  const full = phrases[state.phrase % phrases.length];

  useEffect(() => {
    if (still) return;
    const done = !state.erasing && state.length === full.length;
    const wait = done ? 1800 : state.erasing ? 22 : 48;
    const timer = window.setTimeout(() => {
      setState((s) => {
        if (done) return { ...s, erasing: true };
        if (s.erasing && s.length === 0) return { phrase: s.phrase + 1, length: 0, erasing: false };
        return { ...s, length: s.length + (s.erasing ? -1 : 1) };
      });
    }, wait);
    return () => window.clearTimeout(timer);
  }, [state, full, still]);

  return still ? phrases[0] : full.slice(0, state.length);
}
