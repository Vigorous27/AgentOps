import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { PieChart, Pie } from "recharts";
import {
  Plus,
  GitPullRequest,
  ScanLine,
  Clock3,
  CircleCheck,
  ChevronRight,
  ArrowRight,
} from "lucide-react";
import { type Review, api } from "./api";
export const levels = ["Critical", "High", "Medium", "Low", "Informational"];
export function Dashboard({ rows }: { rows: Review[] }) {
  const all = rows.flatMap((r) => r.findings);
  const slices = levels.map((name, i) => ({
    name,
    value: all.filter((f) => f.severity === name).length,
    fill: ["#ff516f", "#ff906e", "#eabd56", "#77aaff", "#9d92d9"][i],
  }));
  const sources = all.flatMap((f) => f.sources);
  const trend = rows.slice(0, 12).reverse();
  return (
    <>
      <header>
        <div>
          <h1>Dashboard</h1>
          <p>Review activity and findings across your workspace.</p>
        </div>
        <Link className="primary" to="/new">
          <Plus />
          New review
        </Link>
      </header>
      <div className="stats">
        {[GitPullRequest, ScanLine, Clock3, CircleCheck].map((Icon, i) => (
          <article key={i}>
            <div className="row">
              <Icon />
              {["Total reviews", "Total findings", "Pending", "Approved"][i]}
            </div>
            <strong>
              {
                [
                  rows.length,
                  all.length,
                  all.filter((f) => f.status === "Pending").length,
                  all.filter((f) => f.status === "Approved").length,
                ][i]
              }
            </strong>
          </article>
        ))}
      </div>
      <div className="charts">
        <article>
          <h2>Severity breakdown</h2>
          <div className="donut">
            <div className="relative">
              {all.length > 0 && (
                <PieChart width={150} height={150}>
                  <Pie
                    isAnimationActive={false}
                    data={slices}
                    dataKey="value"
                    innerRadius={55}
                    outerRadius={70}
                    paddingAngle={3}
                    stroke="none"
                  />
                </PieChart>
              )}
              <div className="center">
                <strong>{all.length}</strong>Findings
              </div>
            </div>
            <div>
              {slices.map((s) => (
                <header key={s.name}>
                  <span>
                    <i style={{ background: s.fill }} />
                    {s.name}
                  </span>
                  {s.value}
                </header>
              ))}
            </div>
          </div>
        </article>
        <article>
          <h2>Findings by source</h2>
          {[...new Set(sources)].map((s) => {
            const n = sources.filter((x) => x === s).length;
            return (
              <div key={s}>
                <header>
                  <span>{s}</span>
                  {n}
                </header>
                <meter value={n} max={all.length} />
              </div>
            );
          })}
          <p>Shared matches count once per source.</p>
        </article>
        <article>
          <h2>Review trend</h2>
          <p>Findings per review</p>
          <div className="trend">
            {trend.map((r) => (
              <Link
                key={r.id}
                to={"/review/" + r.id}
                title={r.name}
                style={{
                  height:
                    Math.max(
                      5,
                      (r.findings.length /
                        Math.max(1, ...trend.map((x) => x.findings.length))) *
                        85,
                    ) + "%",
                }}
              >
                <span>{r.findings.length}</span>
              </Link>
            ))}
          </div>
          <header>
            <small>OLDER</small>
            <small>LATEST</small>
          </header>
        </article>
      </div>
      <header>
        <h2>Recent reviews</h2>
        <Link className="row accent" to="/history">
          View history <ArrowRight />
        </Link>
      </header>
      <HistoryList rows={rows.slice(0, 5)} recent />
    </>
  );
}
export function HistoryList({
  rows,
  recent,
}: {
  rows: Review[];
  recent?: boolean;
}) {
  const [q, set] = useState(""),
    [page, go] = useState(0);
  const filtered = rows.filter((r) =>
    (r.name + " " + r.status).toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <>
      {!recent && (
        <input
          aria-label="Filter reviews"
          placeholder="Filter by name or status"
          value={q}
          onChange={(e) => {
            set(e.target.value);
            go(0);
          }}
        />
      )}
      <article className="list">
        {!filtered.length && (
          <p>
            No reviews found.{" "}
            <Link className="accent" to="/new">
              Start a review
            </Link>
          </p>
        )}
        {filtered.slice(page * 8, page * 8 + 8).map((r) => (
          <Link key={r.id} to={"/review/" + r.id}>
            <strong className="row">
              <GitPullRequest />
              {r.name}
            </strong>
            <span>{new Date(r.created).toLocaleString()}</span>
            <span>{r.findings.length} findings</span>
            <span className={r.status === "Reviewed" ? "accent" : "Medium"}>
              {r.status}
            </span>
            <ChevronRight />
          </Link>
        ))}
      </article>
      {filtered.length > 8 && (
        <header>
          <button disabled={!page} onClick={() => go(page - 1)}>
            Previous
          </button>
          {page + 1}
          <button
            disabled={page * 8 + 8 >= filtered.length}
            onClick={() => go(page + 1)}
          >
            Next
          </button>
        </header>
      )}
    </>
  );
}
export function Evaluation() {
  const { data, error } = useQuery({
    queryKey: ["metrics"],
    queryFn: () => api<Record<string, Record<string, number>>>("evaluation"),
  });
  return (
    <>
      <h1>AI evaluation</h1>
      <p>
        Mock provider · 10 synthetic fixtures · Exact file, line and category
        match
      </p>
      <p>
        Each version runs a fixed subset of rules. These scores measure the test
        harness only.
      </p>
      {error ? (
        <p role="alert">{error.message}</p>
      ) : !data ? (
        <p>Loading metrics…</p>
      ) : (
        <div className="steps">
          {Object.entries(data).map(([v, m]) => (
            <article key={v}>
              <h2>Prompt {v}</h2>
              {Object.entries({
                precision: "Precision",
                recall: "Recall",
                f1: "F1",
                tp: "True positives",
                fp: "False positives",
                fn: "False negatives",
                invalid: "Invalid outputs",
                location: "Location accuracy",
                ms: "Total latency (ms)",
              }).map(([k, label]) => (
                <header key={k}>
                  {label}
                  <strong>{m[k] ?? "—"}</strong>
                </header>
              ))}
            </article>
          ))}
        </div>
      )}
    </>
  );
}
