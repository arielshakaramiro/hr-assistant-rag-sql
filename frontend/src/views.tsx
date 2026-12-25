// Dashboard views. The assistant is the primary feature; these read-only views show the
// signed-in employee's own leave/attendance/claims (and, for HR, the team overview and
// operational metrics) directly from the backend.
import { useEffect, useState } from "react";
import {
  api,
  type AnomalyFlag,
  type AttendanceSummary,
  type ClaimsSummary,
  type EmployeeDetail,
  type HandbookGaps,
  type LeaveSummary,
  type MetricsData,
  type MonthlyTrends,
  type RosterRow,
  type TeamOverview,
} from "./api";
import { Icon } from "./Icon";

export function MetricsView() {
  const [m, setM] = useState<MetricsData | null>(null);
  useEffect(() => {
    api
      .metrics()
      .then((r) => setM(r.data))
      .catch(() => setM(null));
  }, []);
  return (
    <div className="page">
      <h2>Metrics</h2>
      <p className="lead">Live operational metrics for the assistant (metadata only — no stored questions).</p>
      {!m ? (
        <p className="lead">Loading…</p>
      ) : m.count === 0 ? (
        <p className="lead">No queries recorded yet. Ask the assistant something first.</p>
      ) : (
        <>
          <div className="cards">
            <div className="card">
              <div className="k">
                <Icon name="clock" size={14} /> p95 latency
              </div>
              <div className="v">
                {m.p95_latency_ms} <small>ms</small>
              </div>
            </div>
            <div className="card">
              <div className="k">
                <Icon name="clock" size={14} /> p95 time-to-first-token
              </div>
              <div className="v">
                {m.p95_ttft_ms} <small>ms</small>
              </div>
            </div>
            <div className="card">
              <div className="k">Mean cost / query</div>
              <div className="v">${m.mean_cost_usd.toFixed(4)}</div>
            </div>
            <div className="card">
              <div className="k">Failure rate</div>
              <div className="v">{(m.failure_rate * 100).toFixed(1)}%</div>
            </div>
            <div className="card">
              <div className="k">Queries</div>
              <div className="v">{m.count}</div>
            </div>
          </div>
          <table className="data">
            <thead>
              <tr>
                <th>Route</th>
                <th>Count</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(m.by_route).map(([route, n]) => (
                <tr key={route}>
                  <td>{route}</td>
                  <td>{n}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}

export function StatusView() {
  const [h, setH] = useState<{ status: string; version: string } | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    api
      .health()
      .then(setH)
      .catch(() => setFailed(true));
  }, []);

  return (
    <div className="page">
      <h2>Status</h2>
      <p className="lead">Live service status for the demo.</p>
      <div className="cards">
        <div className="card">
          <div className="k">
            <Icon name="shield" size={14} /> API
          </div>
          <div className="v">
            {failed ? (
              <span className="pill warn">offline</span>
            ) : !h ? (
              "…"
            ) : (
              <span className="pill ok">{h.status === "ok" ? "online" : h.status}</span>
            )}
          </div>
        </div>
        <div className="card">
          <div className="k">Version</div>
          <div className="v">{h?.version ?? "…"}</div>
        </div>
      </div>
    </div>
  );
}

export function LeaveView() {
  const [d, setD] = useState<LeaveSummary | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    api
      .myLeave()
      .then((r) => setD(r.data))
      .catch(() => setFailed(true));
  }, []);

  if (failed) return <p className="lead">Could not load your leave.</p>;
  if (!d) return <p className="lead">Loading…</p>;

  return (
    <div className="page">
      <h2>My leave</h2>
      <p className="lead">Your leave balance and requests (2026).</p>
      <div className="cards">
        <div className="card">
          <div className="k">
            <Icon name="leave" size={14} /> Remaining
          </div>
          <div className="v">
            {d.remaining_days} <small>days</small>
          </div>
        </div>
        <div className="card">
          <div className="k">Entitlement</div>
          <div className="v">
            {d.entitlement_days} <small>days</small>
          </div>
        </div>
        <div className="card">
          <div className="k">Used</div>
          <div className="v">
            {d.used_days} <small>days</small>
          </div>
        </div>
      </div>
      {d.records.length === 0 ? (
        <p className="lead">No leave requests yet.</p>
      ) : (
        <table className="data">
          <thead>
            <tr>
              <th>Type</th>
              <th>Dates</th>
              <th>Days</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {d.records.map((r, i) => (
              <tr key={i}>
                <td>{r.leave_type}</td>
                <td>{dateRange(r.start_date, r.end_date)}</td>
                <td>{r.days}</td>
                <td>
                  <span className={pill(r.status)}>{r.status}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export function AttendanceView() {
  const [d, setD] = useState<AttendanceSummary | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    api
      .myAttendance()
      .then((r) => setD(r.data))
      .catch(() => setFailed(true));
  }, []);

  if (failed) return <p className="lead">Could not load your attendance.</p>;
  if (!d) return <p className="lead">Loading…</p>;

  return (
    <div className="page">
      <h2>Attendance</h2>
      <p className="lead">Your attendance summary.</p>
      <div className="cards">
        {["present", "late", "absent"].map((s) => (
          <div className="card" key={s}>
            <div className="k">{s[0].toUpperCase() + s.slice(1)}</div>
            <div className="v">
              {d.counts[s] ?? 0} <small>days</small>
            </div>
          </div>
        ))}
      </div>
      {d.records.length === 0 ? (
        <p className="lead">No attendance records yet.</p>
      ) : (
        <table className="data">
          <thead>
            <tr>
              <th>Date</th>
              <th>Status</th>
              <th>Minutes late</th>
            </tr>
          </thead>
          <tbody>
            {d.records.map((r, i) => (
              <tr key={i}>
                <td>{fmtDate(r.work_date)}</td>
                <td>
                  <span className={pill(r.status)}>{r.status}</span>
                </td>
                <td>{r.minutes_late}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export function ClaimsView() {
  const [d, setD] = useState<ClaimsSummary | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    api
      .myClaims()
      .then((r) => setD(r.data))
      .catch(() => setFailed(true));
  }, []);

  if (failed) return <p className="lead">Could not load your claims.</p>;
  if (!d) return <p className="lead">Loading…</p>;

  return (
    <div className="page">
      <h2>My claims</h2>
      <p className="lead">Your reimbursement claims.</p>
      {d.claims.length === 0 ? (
        <p className="lead">No claims yet.</p>
      ) : (
        <table className="data">
          <thead>
            <tr>
              <th>Type</th>
              <th>Amount</th>
              <th>Submitted</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {d.claims.map((c, i) => (
              <tr key={i}>
                <td>{c.claim_type}</td>
                <td>{rupiah(c.amount)}</td>
                <td>{fmtDate(c.submitted)}</td>
                <td>
                  <span className={pill(c.status)}>{c.status}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

// "approved"/"paid"/"present" read as positive; everything else (pending/late/absent/…) as a
// warning. Reuses the existing .pill ok|warn chips — no new styling.
const OK_STATUS = new Set(["approved", "paid", "present"]);
const pill = (status: string): string => `pill ${OK_STATUS.has(status) ? "ok" : "warn"}`;

const rupiah = (n: number): string => `Rp ${n.toLocaleString("en-US")}`;

// ISO date/datetime → "5 Nov 2026". A leave entry spanning days shows a compact range.
const fmtDate = (iso: string): string =>
  new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
const dateRange = (start: string, end: string): string =>
  start === end ? fmtDate(start) : `${fmtDate(start)} – ${fmtDate(end)}`;

// Build a CSV string from a header row and data rows, quoting every field so commas and quotes
// in values are safe. Client-side only — exports the aggregates already loaded, no new request.
const toCsv = (header: string[], rows: (string | number)[][]): string => {
  const esc = (v: string | number): string => `"${String(v).replace(/"/g, '""')}"`;
  return [header, ...rows].map((r) => r.map(esc).join(",")).join("\n");
};

// Trigger a browser download of `text` as `filename`, via a transient object URL.
const download = (filename: string, text: string, mime = "text/csv;charset=utf-8"): void => {
  const url = URL.createObjectURL(new Blob([text], { type: mime }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
};

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// A lightweight 12-column bar chart, pure CSS/divs (no chart dependency). Each bar's height is a
// percentage of the series max; a zero series renders flat. `fmt` labels the hovered value.
function TrendChart({
  title,
  values,
  fmt,
}: {
  title: string;
  values: number[];
  fmt: (n: number) => string;
}) {
  const max = Math.max(1, ...values);
  return (
    <div className="trend">
      <div className="trend-title">{title}</div>
      <div className="bars" role="img" aria-label={title}>
        {values.map((v, i) => (
          <div className="bar-col" key={MONTHS[i]}>
            <div
              className="bar"
              style={{ height: `${(v / max) * 100}%` }}
              title={`${MONTHS[i]}: ${fmt(v)}`}
            />
            <div className="bar-x">{MONTHS[i]}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

// The inline drill-down panel: one employee's own leave/attendance/claims (GET /admin/employee/
// {id}). Shown when a roster row is clicked; the numbers match the employee's own self-service view.
// Mounted with key={id} by the parent, so each selection remounts it with fresh state — no need
// to reset inside the effect (avoids a synchronous setState-in-effect).
function EmployeePanel({ id, onClose }: { id: number; onClose: () => void }) {
  const [d, setD] = useState<EmployeeDetail | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    api
      .employeeDetail(id)
      .then((r) => setD(r.data))
      .catch(() => setFailed(true));
  }, [id]);

  return (
    <div className="drilldown">
      <div className="drilldown-head">
        <h3>{d ? d.full_name : "Employee"}</h3>
        <button className="fbtn" type="button" onClick={onClose}>
          <Icon name="menu" size={14} /> Close
        </button>
      </div>
      {failed ? (
        <p className="lead">Could not load this employee.</p>
      ) : !d ? (
        <p className="lead">Loading…</p>
      ) : (
        <>
          <p className="lead">
            {d.department} · {d.role}
          </p>
          <div className="cards">
            <div className="card">
              <div className="k">
                <Icon name="leave" size={14} /> Leave remaining
              </div>
              <div className="v">
                {d.leave.remaining_days} <small>of {d.leave.entitlement_days}</small>
              </div>
            </div>
            <div className="card">
              <div className="k">Leave used</div>
              <div className="v">
                {d.leave.used_days} <small>days</small>
              </div>
            </div>
            <div className="card">
              <div className="k">Claims</div>
              <div className="v">{d.claims.claims.length}</div>
            </div>
          </div>
          {d.leave.records.length > 0 && (
            <table className="data">
              <thead>
                <tr>
                  <th>Leave type</th>
                  <th>Dates</th>
                  <th>Days</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {d.leave.records.map((r, i) => (
                  <tr key={i}>
                    <td>{r.leave_type}</td>
                    <td>{dateRange(r.start_date, r.end_date)}</td>
                    <td>{r.days}</td>
                    <td>
                      <span className={pill(r.status)}>{r.status}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </div>
  );
}

// HR-admin only (role-gated in App.tsx; the backend 403 is the real gate). Whole-company
// aggregates from GET /api/v1/admin/team — no raw per-employee leave/claim rows. A department
// filter narrows every aggregate; clicking a roster row drills down to one employee; the trend
// chart and CSV export read the data already loaded.
export function TeamView() {
  const [t, setT] = useState<TeamOverview | null>(null);
  const [trends, setTrends] = useState<MonthlyTrends | null>(null);
  const [gaps, setGaps] = useState<HandbookGaps | null>(null);
  const [anomalies, setAnomalies] = useState<AnomalyFlag[]>([]);
  const [dept, setDept] = useState<string>("");
  const [selected, setSelected] = useState<RosterRow | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    api
      .team(dept || undefined)
      .then((r) => setT(r.data))
      .catch(() => setFailed(true));
  }, [dept]);

  // Trends, gaps and anomalies are whole-company (not re-fetched per department filter) — once.
  useEffect(() => {
    api
      .trends()
      .then((r) => setTrends(r.data))
      .catch(() => setTrends(null));
    api
      .gaps()
      .then((r) => setGaps(r.data))
      .catch(() => setGaps(null));
    api
      .anomalies()
      .then((r) => setAnomalies(r.data))
      .catch(() => setAnomalies([]));
  }, []);

  if (failed) return <p className="lead">Could not load the team dashboard.</p>;
  if (!t) return <p className="lead">Loading…</p>;

  // Department options come from the unfiltered by_department rollup, so the dropdown is stable
  // even while a filter is active (an active filter collapses by_department to one key).
  const exportRoster = () =>
    download(
      `team-roster${dept ? `-${dept}` : ""}.csv`,
      toCsv(
        ["Name", "Department", "Role", "Entitlement", "Used", "Remaining"],
        t.roster.map((r) => [
          r.full_name,
          r.department,
          r.role,
          r.entitlement_days,
          r.used_days,
          r.remaining_days,
        ]),
      ),
    );

  // Fetch the server-built company report (all aggregates in one document) and save it.
  const downloadReport = () =>
    api.report().then((r) => download(r.data.filename, r.data.content, "text/plain;charset=utf-8"));

  return (
    <div className="page">
      <h2>Team overview</h2>
      <p className="lead">Whole-company aggregates for HR. Read-only — no individual records.</p>

      <div className="toolbar">
        <label className="filter">
          Department
          <select
            value={dept}
            onChange={(e) => {
              setDept(e.target.value);
              setSelected(null); // a drill-down may not be in the newly filtered roster
            }}
          >
            <option value="">All</option>
            {DEPARTMENTS.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </label>
        <div className="toolbar-actions">
          <button className="fbtn" type="button" onClick={exportRoster}>
            <Icon name="claim" size={14} /> Export CSV
          </button>
          <button className="fbtn" type="button" onClick={downloadReport}>
            <Icon name="chart" size={14} /> Download report
          </button>
        </div>
      </div>

      <div className="cards">
        <div className="card">
          <div className="k">
            <Icon name="leave" size={14} /> Headcount
          </div>
          <div className="v">{t.headcount}</div>
        </div>
        <div className="card">
          <div className="k">Leave remaining (2026)</div>
          <div className="v">
            {t.leave.remaining_days} <small>of {t.leave.entitlement_days} days</small>
          </div>
        </div>
        <div className="card">
          <div className="k">Leave used</div>
          <div className="v">
            {t.leave.used_days} <small>days</small>
          </div>
        </div>
        <div className="card">
          <div className="k">Pending requests</div>
          <div className="v">{t.leave.pending_requests}</div>
        </div>
      </div>

      {anomalies.length > 0 && (
        <>
          <h3>Needs attention</h3>
          <div className="flags">
            {anomalies.map((a) => (
              <div className={`flag ${a.severity}`} key={a.code}>
                <Icon name="shield" size={15} />
                <span>{a.label}</span>
              </div>
            ))}
          </div>
        </>
      )}

      {trends && (
        <>
          <h3>Monthly trends (2026)</h3>
          <div className="trends">
            <TrendChart
              title="Leave days taken"
              values={trends.leave_days}
              fmt={(n) => `${n} days`}
            />
            <TrendChart title="Claim amount" values={trends.claim_amount} fmt={rupiah} />
          </div>
        </>
      )}

      {gaps && gaps.policy_total > 0 && (
        <>
          <h3>Handbook gaps</h3>
          <p className="lead">
            Policy questions the assistant couldn't answer from the handbook — where to improve it.
            From query metadata only; no questions are stored.
          </p>
          <div className="cards">
            <div className="card">
              <div className="k">Policy abstain rate</div>
              <div className="v">
                {(gaps.abstain_rate * 100).toFixed(0)}
                <small>%</small>
              </div>
            </div>
            <div className="card">
              <div className="k">Abstained</div>
              <div className="v">
                {gaps.policy_abstained} <small>of {gaps.policy_total}</small>
              </div>
            </div>
          </div>
          <table className="data">
            <thead>
              <tr>
                <th>Route</th>
                <th>Queries</th>
                <th>Abstained</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(gaps.by_route).map(([route, v]) => (
                <tr key={route}>
                  <td>{route}</td>
                  <td>{v.total}</td>
                  <td>{v.abstained}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      <h3>By department</h3>
      <table className="data">
        <thead>
          <tr>
            <th>Department</th>
            <th>Headcount</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(t.by_department).map(([d, n]) => (
            <tr key={d}>
              <td>{d}</td>
              <td>{n}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Attendance (team)</h3>
      <table className="data">
        <thead>
          <tr>
            <th>Status</th>
            <th>Records</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(t.attendance).map(([status, n]) => (
            <tr key={status}>
              <td>
                <span className={pill(status)}>{status}</span>
              </td>
              <td>{n}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Claims by status</h3>
      <table className="data">
        <thead>
          <tr>
            <th>Status</th>
            <th>Count</th>
            <th>Total amount</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(t.claims_count).map(([status, n]) => (
            <tr key={status}>
              <td>
                <span className={pill(status)}>{status}</span>
              </td>
              <td>{n}</td>
              <td>{rupiah(t.claims_amount[status] ?? 0)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Roster</h3>
      <p className="lead">Select an employee to see their own records.</p>
      <table className="data">
        <thead>
          <tr>
            <th>Name</th>
            <th>Department</th>
            <th>Role</th>
            <th>Leave remaining</th>
          </tr>
        </thead>
        <tbody>
          {t.roster.map((row) => (
            <tr
              key={row.employee_id}
              className={`rowlink${selected?.employee_id === row.employee_id ? " selected" : ""}`}
              onClick={() => setSelected(row)}
            >
              <td>{row.full_name}</td>
              <td>{row.department}</td>
              <td>{row.role}</td>
              <td>
                {row.remaining_days} <small>of {row.entitlement_days}</small>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {selected && (
        <EmployeePanel
          key={selected.employee_id}
          id={selected.employee_id}
          onClose={() => setSelected(null)}
        />
      )}
    </div>
  );
}

// Fixed department set for the filter dropdown (matches the seed). Kept here rather than derived
// from a filtered response so the options don't collapse when a filter is active.
const DEPARTMENTS = ["Engineering", "People", "Finance"];
