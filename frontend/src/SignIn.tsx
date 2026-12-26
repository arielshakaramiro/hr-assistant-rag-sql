import { useState } from "react";
import { api, ApiError } from "./api";
import { AsciiWave } from "./fx/AsciiWave";
import { BlurText } from "./fx/BlurText";
import { Icon } from "./Icon";

const FEATURES = [
  { icon: "doc", title: "Cited policy answers", text: "Open the handbook passage behind a reply." },
  { icon: "db", title: "Guarded records queries", text: "SQL is checked, read-only and shown to you." },
  { icon: "shield", title: "Row-level security", text: "Employees only see their own records." },
] as const;

const TRACE = [
  ["route", "records question"],
  ["guard", "read-only SELECT"],
  ["scope", "signed-in employee only"],
  ["answer", "with the query attached"],
] as const;

/** Left side of the sign-in screen: what the assistant does, with an illustrative request path. */
function Showcase() {
  return (
    <section className="showcase" aria-label="About HR Assistant">
      <p className="eyebrow">
        <span className="pulse" /> Policy search and records, in one place
      </p>
      <p className="headline">
        <BlurText text="HR answers you can verify." accent={1} delay={0.1} />
      </p>
      <ul className="features">
        {FEATURES.map((f) => (
          <li key={f.title}>
            <span className="tile">
              <Icon name={f.icon} size={17} />
            </span>
            <span>
              <strong>{f.title}</strong>
              {f.text}
            </span>
          </li>
        ))}
      </ul>
      <div className="trace">
        <p>Example request path</p>
        <ol>
          {TRACE.map(([step, detail]) => (
            <li key={step}>
              <b>{step}</b> {detail}
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

export function SignIn({ onSignedIn }: { onSignedIn: () => void }) {
  const [email, setEmail] = useState("maya@example.com");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    setBusy(true);
    try {
      await api.login(email, password);
      onSignedIn();
    } catch (ex) {
      if (ex instanceof ApiError && ex.status === 401) setErr("Email or password is incorrect.");
      else setErr("Couldn't sign in. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="signin-wrap">
      <AsciiWave />
      <Showcase />
      <form className="signin" onSubmit={submit}>
        <h1 className="brand">
          <span className="mark">
            <Icon name="logo" size={28} />
          </span>
          HR Assistant <span className="tag">sample</span>
        </h1>
        <p className="sub">Sign in to ask about policy and your own records</p>
        {err && (
          <p className="err" role="alert">
            {err}
          </p>
        )}
        <div className="field">
          <label htmlFor="email">Email</label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="username"
            required
          />
        </div>
        <div className="field">
          <label htmlFor="pw">Password</label>
          <input
            id="pw"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
        </div>
        <button className="send" type="submit" disabled={busy}>
          {busy ? "Signing in…" : "Sign in"}
        </button>
        <p className="demo-note">
          Demo accounts are listed in the project README (sample data).
        </p>
      </form>
    </main>
  );
}
