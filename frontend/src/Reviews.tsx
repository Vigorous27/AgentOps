import { useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { Highlight, themes } from "prism-react-renderer";
import { useMutation } from "@tanstack/react-query";
import { Trash2, ScanLine } from "lucide-react";
import { type Review, type Config, type Finding, api } from "./api";
import { client, ErrorText } from "./App";
import { levels } from "./Dashboard";
export function NewReview({ config, demo }: { config: Config; demo: boolean }) {
  const [kind, choose] = useState("Fixture"),
    [fixture, pick] = useState(Object.keys(config.samples)[0]),
    [mode, setMode] = useState("Mock");
  const navigate = useNavigate();
  const submit = useMutation({
    mutationFn: (f: FormData) =>
      api<Review>("reviews", "POST", {
        ...Object.fromEntries(f),
        mode,
        consent: f.has("consent"),
        bandit: f.has("bandit"),
        semgrep: f.has("semgrep"),
      }),
    onSuccess: (r) => {
      client.setQueryData<Review[]>(["reviews"], (rows) => [
        r,
        ...(rows || []),
      ]);
      navigate("/review/" + r.id);
    },
  });
  return (
    <>
      <h1>New review</h1>
      <p>Python · Only review code you have permission to share.</p>
      <article className="form">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submit.mutate(new FormData(e.currentTarget));
          }}
        >
          {!demo && (
            <div className="row">
              {["Fixture", "GitHub PR", "Python"].map((k) => (
                <button
                  type="button"
                  aria-pressed={kind === k}
                  key={k}
                  onClick={() => choose(k)}
                >
                  {k}
                </button>
              ))}
            </div>
          )}
          {kind === "Fixture" ? (
            <>
              <label>
                Sample
                <select
                  name="fixture"
                  value={fixture}
                  onChange={(e) => pick(e.target.value)}
                >
                  {Object.keys(config.samples).map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </label>
              <Code code={config.samples[fixture]} />
            </>
          ) : kind === "GitHub PR" ? (
            <label>
              Public pull request URL
              <input
                type="url"
                required
                pattern="https://github.com/.+/.+/pull/[0-9]+/?"
                name="url"
                placeholder="https://github.com/owner/repository/pull/123"
              />
            </label>
          ) : (
            <label>
              Python sample
              <textarea name="code" required maxLength={48000} rows={9} />
            </label>
          )}
          <label>
            Analysis mode
            <select value={mode} onChange={(e) => setMode(e.target.value)}>
              <option value="Rules">Deterministic checks</option>
              <option value="Mock">Checks + mock AI</option>
              {config.ai && !demo && (
                <option value="External">Checks + external AI</option>
              )}
            </select>
          </label>
          {!demo && (
            <>
              <label>
                <input type="checkbox" name="bandit" defaultChecked /> Run
                Bandit
              </label>
              <label>
                <input type="checkbox" name="semgrep" /> Run Semgrep (requires
                local installation)
              </label>
            </>
          )}
          {mode === "External" && (
            <label>
              <input type="checkbox" name="consent" required /> I authorize
              sending file names and code to the configured provider. Redaction
              can miss secrets. Charges and provider retention may apply.
            </label>
          )}
          <button disabled={submit.isPending} className="primary">
            <ScanLine />
            {submit.isPending ? "Analyzing…" : "Run review"}
          </button>
          <ErrorText error={submit.error} />
        </form>
      </article>
    </>
  );
}
function Code({ code }: { code: string }) {
  return (
    <Highlight theme={themes.vsDark} language="python" code={code}>
      {({ tokens, getTokenProps }) => (
        <pre>
          {tokens.map((line, i) => (
            <div key={i}>
              {line.map((token, j) => (
                <span key={j} {...getTokenProps({ token })} />
              ))}
            </div>
          ))}
        </pre>
      )}
    </Highlight>
  );
}
export function Results({ rows }: { rows: Review[] }) {
  const { id } = useParams(),
    navigate = useNavigate();
  const r = rows.find((item) => String(item.id) === id);
  const [filters, set] = useState<Record<string, string>>({}),
    [q, search] = useState(""),
    [sort, order] = useState("Severity"),
    [selected, pick] = useState<number>();
  const path = "reviews/" + id;
  const change = useMutation({
    mutationFn: ({
      fid,
      status,
      note,
    }: {
      fid: number;
      status: string;
      note: string;
    }) => api<Review>(path + "/findings/" + fid, "PATCH", { status, note }),
    onSuccess: (updated) =>
      client.setQueryData<Review[]>(["reviews"], (old) =>
        old?.map((x) => (x.id === updated.id ? updated : x)),
      ),
  });
  const remove = useMutation({
    mutationFn: () => api(path, "DELETE"),
    onSuccess: () => {
      client.setQueryData<Review[]>(["reviews"], (old) =>
        old?.filter((x) => x.id !== r?.id),
      );
      navigate("/history");
    },
  });
  if (!r)
    return (
      <p>
        Review unavailable. <Link to="/">Dashboard</Link>
      </p>
    );
  const fields = ["severity", "file", "sources", "category", "status"] as const;
  const matches = r.findings
    .filter(
      (f) =>
        fields.every(
          (k) => !filters[k] || [f[k]].flat().includes(filters[k]),
        ) &&
        [f.title, f.rule, f.file, f.category]
          .join(" ")
          .toLowerCase()
          .includes(q.toLowerCase()),
    )
    .sort((a, b) =>
      sort === "Severity"
        ? levels.indexOf(a.severity) - levels.indexOf(b.severity)
        : a.file.localeCompare(b.file) || a.line - b.line,
    );
  const active = matches.find((f) => f.id === selected) || matches[0];
  return (
    <>
      <header>
        <div>
          <h1>{r.name}</h1>
          <p>
            {r.status} · {r.info.ms} ms · {r.info.engines.join(" + ")}{" "}
            {r.info.state} {r.info.sha?.slice(0, 8)}
          </p>
        </div>
        <button
          onClick={() =>
            confirm("Delete review and all findings?") && remove.mutate()
          }
        >
          <Trash2 />
          Delete
        </button>
      </header>
      {r.info.notes.map((n, i) => (
        <p key={i} className="Medium">
          {n}
        </p>
      ))}
      <ErrorText error={change.error || remove.error} />
      <div className="filters">
        <input
          aria-label="Search findings"
          placeholder="Search findings"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        {fields.map((k) => (
          <select
            key={k}
            aria-label={k}
            value={filters[k] || ""}
            onChange={(e) => set({ ...filters, [k]: e.target.value })}
          >
            <option value="">All · {k}</option>
            {[...new Set(r.findings.flatMap((f) => f[k]))].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        ))}
        <select aria-label="Sort" onChange={(e) => order(e.target.value)}>
          <option>Severity</option>
          <option>Location</option>
        </select>
      </div>
      <div className="split">
        <article className="results">
          <h2>Findings · {matches.length}</h2>
          {!matches.length && <p>No matching findings.</p>}
          {matches.map((f) => (
            <button
              key={f.id}
              aria-pressed={active.id === f.id}
              onClick={() => pick(f.id)}
            >
              <span className={f.severity}>● {f.severity}</span> · {f.status}
              <strong>{f.title}</strong>
              {f.file}:{f.line}
            </button>
          ))}
        </article>
        {active && (
          <Evidence
            key={active.id}
            finding={active}
            busy={change.isPending}
            decide={(status, note) =>
              change.mutate({ fid: active.id, status, note })
            }
          />
        )}
      </div>
    </>
  );
}
function Evidence({
  finding: f,
  busy,
  decide,
}: {
  finding: Finding;
  busy: boolean;
  decide: (s: string, note: string) => void;
}) {
  const [note, write] = useState(f.note || "");
  return (
    <article>
      <header>
        <span className={f.severity}>
          {f.severity} · {f.rule}
        </span>
        <span className="tag">{f.status}</span>
      </header>
      <h2>{f.title}</h2>
      <p>
        {f.category} · {f.confidence} confidence · {f.sources.join(" + ")}
      </p>
      <h3>
        {f.file}:{f.line}
      </h3>
      <Code code={f.evidence} />
      <p>{f.description}</p>
      <h3>Potential impact</h3>
      <p>{f.impact}</p>
      <h3>Remediation</h3>
      <p>{f.remediation}</p>
      <label>
        Reviewer's note
        <textarea
          maxLength={400}
          rows={2}
          placeholder="What did you check? Avoid sensitive details."
          value={note}
          onChange={(e) => write(e.target.value)}
        />
      </label>
      <p>
        {note === (f.note || "")
          ? note
            ? "Saved with this decision"
            : "Notes save with your decision."
          : "Unsaved note"}
      </p>
      <div className="row">
        {note !== (f.note || "") && (
          <button disabled={busy} onClick={() => decide(f.status, note)}>
            Save note
          </button>
        )}
        {["Approve", "Reject", "Dismiss", "Reset"].map((label, i) => {
          const status = ["Approved", "Rejected", "Dismissed", "Pending"][i];
          return (
            <button
              className={i === 0 ? "primary" : ""}
              key={label}
              disabled={busy || f.status === status}
              onClick={() => decide(status, note)}
            >
              {label}
            </button>
          );
        })}
      </div>
    </article>
  );
}
