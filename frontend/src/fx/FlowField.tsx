import { useEffect, useRef } from "react";
import { onThemeChange, runLoop, token } from "./loop";

const VERTEX = "attribute vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }";
const FRAGMENT = `
precision mediump float;
uniform vec2 res;
uniform float t;
uniform vec3 base, mid, hi;
void main() {
  vec2 p = (gl_FragCoord.xy * 2.0 - res) / min(res.x, res.y);
  for (int i = 1; i < 6; i++) {
    float f = float(i);
    p.x += 0.6 / f * sin(f * 1.7 * p.y + t * 0.22 + f);
    p.y += 0.5 / f * cos(f * 1.3 * p.x + t * 0.18);
  }
  float a = 0.5 + 0.5 * sin(p.x + p.y * 0.6);
  float b = 0.5 + 0.5 * cos(p.x * 0.8 - p.y);
  vec3 c = mix(base, mid, smoothstep(0.35, 0.95, a));
  c = mix(c, hi, smoothstep(0.72, 1.0, a * b) * 0.55);
  gl_FragColor = vec4(c, 1.0);
}`;

function rgb(hex: string): [number, number, number] {
  const n = parseInt(hex.replace("#", ""), 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}

/** App backdrop: a domain-warped WebGL flow in the theme's blues. Nothing is drawn without WebGL. */
export function FlowField() {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    const gl = canvas?.getContext("webgl", { antialias: false, powerPreference: "low-power" });
    if (!canvas || !gl) return;
    const program = gl.createProgram();
    if (!program) return;
    for (const [type, source] of [
      [gl.VERTEX_SHADER, VERTEX],
      [gl.FRAGMENT_SHADER, FRAGMENT],
    ] as const) {
      const shader = gl.createShader(type);
      if (!shader) return;
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return;
    gl.useProgram(program);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const position = gl.getAttribLocation(program, "p");
    gl.enableVertexAttribArray(position);
    gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);

    const uniform = (name: string) => gl.getUniformLocation(program, name);
    const paint = () => {
      gl.uniform3fv(uniform("base"), rgb(token("--bg")));
      gl.uniform3fv(uniform("mid"), rgb(token("--accent-weak")));
      gl.uniform3fv(uniform("hi"), rgb(token("--accent")));
    };
    paint();
    const offTheme = onThemeChange(paint);
    const stop = runLoop(24, (t) => {
      // Half resolution: the field is soft, so this is invisible and much cheaper.
      const w = Math.max(1, canvas.clientWidth >> 1);
      const h = Math.max(1, canvas.clientHeight >> 1);
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
        gl.viewport(0, 0, w, h);
      }
      gl.uniform2f(uniform("res"), w, h);
      gl.uniform1f(uniform("t"), t);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    });
    return () => {
      stop();
      offTheme();
    };
  }, []);

  return <canvas ref={ref} className="fx fx-flow" aria-hidden="true" />;
}
