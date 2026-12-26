import { useEffect, useRef } from "react";
import { onThemeChange, runLoop, token } from "./loop";

const GLYPHS = " ..::++**##";
const CELL = 14;

/** Sign-in backdrop: slow ribbons drawn as ASCII glyphs in the accent colour. */
export function AsciiWave() {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    let color = token("--accent");
    const offTheme = onThemeChange(() => (color = token("--accent")));

    const stop = runLoop(24, (t) => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = canvas.clientWidth;
      const h = canvas.clientHeight;
      if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
        canvas.width = Math.round(w * dpr);
        canvas.height = Math.round(h * dpr);
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      ctx.font = `${CELL}px "JetBrains Mono", monospace`;
      ctx.fillStyle = color;
      for (let y = 0; y < h; y += CELL) {
        for (let x = 0; x < w; x += CELL) {
          const u = x / w;
          const v = y / h;
          const a = Math.sin((u * 1.6 + v) * 5 + Math.sin(v * 4 + t * 0.35) * 1.4 - t * 0.5);
          const b = Math.sin((u - v * 1.3) * 7 + Math.cos(u * 3 - t * 0.25) * 1.8 + t * 0.3);
          const level = Math.max(0, (a + b) / 2 - 0.15) / 0.85;
          if (level <= 0) continue;
          ctx.globalAlpha = 0.18 + level * 0.62;
          ctx.fillText(GLYPHS[Math.min(GLYPHS.length - 1, Math.ceil(level * (GLYPHS.length - 1)))], x, y + CELL);
        }
      }
    });
    return () => {
      stop();
      offTheme();
    };
  }, []);

  return <canvas ref={ref} className="fx fx-ascii" aria-hidden="true" />;
}
