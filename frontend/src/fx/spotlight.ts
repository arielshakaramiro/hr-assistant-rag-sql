/** Lets cards show a soft highlight under the pointer (styled in fx.css). */
const TARGETS = ".card, .chip, .bubble, .trend, .signin, .composer-inner";

export function startSpotlight(): () => void {
  const move = (e: PointerEvent) => {
    const el = (e.target as Element | null)?.closest<HTMLElement>(TARGETS);
    if (!el) return;
    const box = el.getBoundingClientRect();
    el.style.setProperty("--mx", `${e.clientX - box.left}px`);
    el.style.setProperty("--my", `${e.clientY - box.top}px`);
  };
  document.addEventListener("pointermove", move, { passive: true });
  return () => document.removeEventListener("pointermove", move);
}
