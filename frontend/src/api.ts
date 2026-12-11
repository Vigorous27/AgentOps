export type User = { name: string; demo: boolean };
export type Config = {
  demoOnly: boolean;
  samples: Record<string, string>;
  ai: boolean;
};
export type Finding = {
  id: number;
  title: string;
  rule: string;
  category: string;
  file: string;
  line: number;
  status: string;
  note?: string;
  evidence: string;
  description: string;
  impact: string;
  remediation: string;
  severity: string;
  confidence: string;
  sources: string[];
};
export type Review = {
  id: number;
  name: string;
  status: string;
  created: string;
  info: {
    ms: number;
    mode: string;
    notes: string[];
    sha?: string;
    state?: string;
    engines: string[];
  };
  findings: Finding[];
};
export async function api<T>(
  path: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  const res = await fetch("/api/v1/" + path, {
    method,
    headers: { "Content-Type": "application/json", "X-AgentOps": "1" },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    if (res.status === 401 && path !== "me" && !path.startsWith("auth"))
      window.location.replace("/");
    throw Error(
      (await res.json().catch(() => null))?.detail || "Service unavailable",
    );
  }
  return res.json();
}
