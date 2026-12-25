/** Shared helpers for the decorative canvases. */

/** Calls draw(seconds) at about `fps`. Skips hidden tabs; draws one still frame under reduced motion. */
export function runLoop(fps: number, draw: (t: number) => void): () => void {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced) {
    const still = () => draw(8);
    still();
    window.addEventListener("resize", still);
    const off = onThemeChange(still);
    return () => {
      window.removeEventListener("resize", still);
      off();
    };
  }
  let raf = 0;
  let last = 0;
  const tick = (now: number) => {
    raf = requestAnimationFrame(tick);
    if (document.hidden || now - last < 1000 / fps) return;
    last = now;
    draw(now / 1000);
  };
  raf = requestAnimationFrame(tick);
  return () => cancelAnimationFrame(raf);
}

export function onThemeChange(cb: () => void): () => void {
  const observer = new MutationObserver(cb);
  observer.observe(document.documentElement, { attributeFilter: ["data-theme"] });
  return () => observer.disconnect();
}

export function token(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}
