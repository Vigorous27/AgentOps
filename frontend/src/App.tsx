import { useState } from "react";
import {
  Link,
  NavLink,
  Routes,
  Route,
  useNavigate,
  Navigate,
} from "react-router-dom";
import { QueryClient, useQuery, useMutation } from "@tanstack/react-query";
import {
  Hexagon,
  CodeXml,
  LayoutDashboard,
  Plus,
  History,
  FlaskConical,
  LogOut,
  ArrowRight,
  GitPullRequest,
  ScanLine,
  UserCheck,
  BookOpen,
} from "lucide-react";
import { api, type User, type Review, type Config } from "./api";
import { Dashboard, HistoryList, Evaluation } from "./Dashboard";
import { NewReview, Results } from "./Reviews";
export const client = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
});
function Brand() {
  return (
    <strong className="brand">
      <span>
        <Hexagon size={37} />
        <CodeXml size={19} />
      </span>
      AgentOps
    </strong>
  );
}
function Landing({ config }: { config: Config }) {
  const [auth, set] = useState("");
  const navigate = useNavigate();
  const login = useMutation({
    mutationFn: ({ action, data }: { action: string; data?: unknown }) =>
      api<User>("auth/" + action, "POST", data),
    onSuccess: (u) => {
      client.removeQueries({ queryKey: ["reviews"] });
      client.setQueryData(["me"], u);
      navigate("/");
    },
  });
  const demo = (
    <button
      className="primary"
      disabled={login.isPending}
      onClick={() => login.mutate({ action: "demo" })}
    >
      {login.isPending ? "Opening…" : "Explore demo"} <ArrowRight />
    </button>
  );
  return (
    <div className="landing">
      <header>
        <Brand />
        <div className="row">
          <a href="https://github.com/Vigorous27">@Vigorous27 ↗</a>
          {!config.demoOnly && (
            <button onClick={() => set("login")}>Sign in</button>
          )}
        </div>
      </header>
      <main>
        <section className="hero">
          <div>
            <small>COMPUTING SCIENCE · UNIVERSITY OF ALBERTA</small>
            <h1>
              Python review
              <br />
              <em>with evidence</em>
            </h1>
            <p>
              AgentOps maps checks to changed lines in a pull request. Inspect
              the evidence, compare overlapping reports and record why you
              accepted or dismissed a finding.
            </p>
            {auth ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  login.mutate({
                    action: auth,
                    data: Object.fromEntries(new FormData(e.currentTarget)),
                  });
                }}
              >
                <input
                  aria-label="Username"
                  name="name"
                  required
                  pattern="[a-zA-Z0-9_\\-]{3,40}"
                  placeholder="Username"
                />
                <input
                  name="password"
                  required
                  minLength={12}
                  type="password"
                  placeholder="Password · 12+ characters"
                  aria-label="Password"
                />
                <div className="row">
                  <button className="primary" disabled={login.isPending}>
                    {auth === "login" ? "Sign in" : "Register"}
                  </button>
                  <button
                    type="button"
                    onClick={() => set(auth === "login" ? "register" : "login")}
                  >
                    {auth === "login"
                      ? "Create account"
                      : "Use existing account"}
                  </button>
                  <button type="button" onClick={() => set("")}>
                    Cancel
                  </button>
                </div>
              </form>
            ) : (
              <>
                {demo}
                <p className="muted">
                  Synthetic Python samples · No API key required
                </p>
              </>
            )}
            <ErrorText error={login.error} />
          </div>
          <article className="preview">
            <header>
              <span className="row">
                <GitPullRequest /> study_room_booking.py
              </span>
              <small>CAMPUS EXAMPLE</small>
            </header>
            <pre>
              <b>01</b> capacity = 6{"\n"}
              <mark>
                <b>02</b> + seats = int(input())
              </mark>
              {"\n"}
              <b>03</b> if seats &lt;= capacity:{"\n"}
              <b>04</b>
              {"     "}reserve(seats)
            </pre>
            <section>
              <small className="Medium">● MEDIUM &nbsp; / &nbsp; C09</small>
              <h3>Unchecked integer conversion</h3>
              <p>
                Try −1. It converts to an integer and passes the upper bound.
                The rule flags conversion. The reviewer still has to check the
                lower bound.
              </p>
              <span className="tag">Rules</span>{" "}
              <span className="tag">Mock</span>
            </section>
          </article>
        </section>
        <section className="origin">
          <h2>Why AgentOps?</h2>
          <p>
            I’m a Computing Science student at the University of Alberta. I
            wanted a project where my interests in software engineering, AI and
            security overlap. The question I kept coming back to was simple. If
            two tools flag the same line, how do I decide whether the code
            actually needs to change?
          </p>
          <p>
            The study-room example is my test for that question. A warning
            points to the input. It takes a person who understands what a
            reservation means to ask whether booking zero seats should be
            possible.
          </p>
        </section>
        <div className="byline">
          Portfolio project by{" "}
          <a href="https://github.com/Vigorous27">@Vigorous27</a> · Computing
          Science (Honours)
        </div>
        <section className="steps">
          {[GitPullRequest, ScanLine, UserCheck].map((Icon, i) => (
            <div key={i}>
              <Icon />
              <h3>
                {["Select changes", "Inspect findings", "Record a decision"][i]}
              </h3>
              <p>
                {
                  [
                    "Start with a curated example or review a public PR in local mode.",
                    "Check line numbers, evidence and suggested fixes side by side.",
                    "Approve, reject or dismiss each finding. GitHub stays read-only.",
                  ][i]
                }
              </p>
            </div>
          ))}
        </section>
      </main>
    </div>
  );
}
export function ErrorText({ error }: { error: Error | null }) {
  return error ? <p role="alert">{error.message}</p> : null;
}
export function App() {
  const config = useQuery({
    queryKey: ["config"],
    queryFn: () => api<Config>("config"),
  });
  const me = useQuery({ queryKey: ["me"], queryFn: () => api<User>("me") });
  const list = useQuery({
    queryKey: ["reviews"],
    queryFn: () => api<Review[]>("reviews"),
    enabled: !!me.data,
  });
  const logout = useMutation({
    mutationFn: () => api("logout", "POST"),
    onSuccess: () => {
      client.clear();
      window.location.replace("/");
    },
  });
  if (config.error) return <ErrorText error={config.error} />;
  if (!config.data || me.isPending)
    return <p role="status">Loading workspace…</p>;
  if (!me.data) return <Landing config={config.data} />;
  const user = me.data,
    rows = list.data || [];
  return (
    <div className="shell">
      <aside>
        <Brand />
        <nav>
          <small>WORKSPACE</small>
          <NavLink to="/">
            <LayoutDashboard />
            Dashboard
          </NavLink>
          <NavLink to="/new">
            <Plus />
            New review
          </NavLink>
          <NavLink to="/history">
            <History />
            History
          </NavLink>
          <NavLink to="/evaluation">
            <FlaskConical />
            AI evaluation
          </NavLink>
        </nav>
        <footer>
          <div className="row">
            <BookOpen />
            {user.name}
          </div>
          <button onClick={() => logout.mutate()}>
            <LogOut />
            Sign out
          </button>
        </footer>
      </aside>
      <main>
        {user.demo && (
          <div className="notice">
            <span />
            Demo workspace &nbsp; / &nbsp; Synthetic data · Local mock AI ·
            GitHub writes disabled
          </div>
        )}
        <ErrorText error={list.error || logout.error} />
        {list.isPending ? (
          <p role="status">Loading reviews…</p>
        ) : (
          <Routes>
            <Route path="/" element={<Dashboard rows={rows} />} />
            <Route
              path="/history"
              element={
                <>
                  <h1>Review history</h1>
                  <HistoryList rows={rows} />
                </>
              }
            />
            <Route
              path="/new"
              element={<NewReview config={config.data} demo={user.demo} />}
            />
            <Route path="/evaluation" element={<Evaluation />} />
            <Route path="/review/:id" element={<Results rows={rows} />} />
            <Route path="*" element={<Navigate to="/" />} />
          </Routes>
        )}
        <Link className="sr-only focus:not-sr-only" to="/">
          Back to dashboard
        </Link>
      </main>
    </div>
  );
}
