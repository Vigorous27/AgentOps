import { it, expect, afterEach, vi } from "vitest";
import {
  screen,
  render,
  cleanup,
  fireEvent,
  waitFor,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { App, client } from "../src/App";
const issue = {
  id: 2,
  title: "Potential issue",
  severity: "High",
  sources: ["Rules"],
  file: "demo.py",
  line: 2,
  category: "Validation",
  status: "Pending",
  rule: "C01",
  confidence: "Medium",
  evidence: "<script>unsafe</script>",
  description: "Review",
  impact: "Data",
  remediation: "Fix",
};
const row = {
  id: 1,
  name: "Example",
  status: "Needs review",
  created: new Date().toISOString(),
  findings: [issue],
  info: { engines: ["Rules"], ms: 4, notes: [] },
};
function open(path = "/", signed = true, rows = [row]) {
  const fetcher = vi.fn(async (url: string, opts: RequestInit) => {
    const reply = (data: unknown, status = 200) =>
      new Response(JSON.stringify(data), { status });
    if (url.endsWith("config"))
      return reply({
        demoOnly: false,
        samples: { Example: "x = 2" },
        ai: true,
      });
    if (url.endsWith("/me"))
      return signed
        ? reply({ name: "Dev", demo: false })
        : reply({ detail: "Sign in" }, 401);
    if (url.includes("/auth/")) return reply({ name: "Dev", demo: false });
    if (url.endsWith("evaluation")) return reply({ v1: { recall: 1 } });
    if (opts.method === "PATCH")
      return reply({
        ...row,
        findings: [{ ...issue, ...JSON.parse(String(opts.body)) }],
      });
    if (opts.method === "POST")
      return String(opts.body).includes("reject-me")
        ? reply({ detail: "Invalid sample" }, 422)
        : reply(row);
    return reply(rows);
  });
  vi.stubGlobal("fetch", fetcher);
  render(
    <MemoryRouter initialEntries={[path]}>
      <QueryClientProvider client={client}>
        <App />
      </QueryClientProvider>
    </MemoryRouter>,
  );
  return fetcher;
}
afterEach(() => {
  cleanup();
  client.clear();
  vi.unstubAllGlobals();
});
it("renders loading then counts and navigates to history", async () => {
  open();
  expect(screen.getByRole("status")).toBeTruthy();
  fireEvent.click(await screen.findByText("View history"));
  fireEvent.change(screen.getByLabelText("Filter reviews"), {
    target: { value: "absent" },
  });
  expect(screen.getByText(/No reviews/)).toBeTruthy();
});
it("filters, sorts, escapes HTML and persists decisions", async () => {
  open("/review/1");
  const search = await screen.findByLabelText("Search findings");
  expect(screen.getByText(/● High/)).toBeTruthy();
  expect(document.querySelector("script")).toBeNull();
  fireEvent.change(search, { target: { value: "unknown" } });
  expect(screen.getByText(/No matching/)).toBeTruthy();
  fireEvent.change(search, { target: { value: "issue" } });
  fireEvent.change(screen.getByLabelText("Sort"), {
    target: { value: "Location" },
  });
  fireEvent.change(screen.getByLabelText("severity"), {
    target: { value: "High" },
  });
  for (const label of ["Approve", "Reject", "Dismiss"]) {
    fireEvent.click(screen.getByText(label));
    await waitFor(() =>
      expect(document.querySelector(".tag")?.textContent).toBe(
        label === "Approve" ? "Approved" : label + "ed",
      ),
    );
  }
});
it("validates input and recovers after rejection", async () => {
  open("/new", true, []);
  fireEvent.click(await screen.findByText("GitHub PR"));
  expect(document.querySelector("form")?.checkValidity()).toBe(false);
  fireEvent.click(screen.getByText("Python"));
  const field = screen.getByLabelText("Python sample");
  fireEvent.change(field, { target: { value: "reject-me" } });
  fireEvent.click(screen.getByText("Run review"));
  expect((await screen.findByRole("alert")).textContent).toBe("Invalid sample");
  fireEvent.change(field, { target: { value: "print(2)" } });
  fireEvent.click(screen.getByText("Run review"));
  expect(await screen.findByText("Remediation")).toBeTruthy();
});
it("signs in with valid form fields", async () => {
  open("/", false, []);
  fireEvent.click(await screen.findByText("Sign in"));
  fireEvent.change(screen.getByLabelText("Username"), {
    target: { value: "tester" },
  });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: "synthetic-only" },
  });
  fireEvent.click(screen.getAllByText("Sign in").at(-1)!);
  expect(await screen.findByText(/No reviews/)).toBeTruthy();
});
it("loads evaluation", async () => {
  open("/evaluation");
  expect(await screen.findByText("Prompt v1")).toBeTruthy();
});
it("paginates", async () => {
  open(
    "/history",
    true,
    Array.from({ length: 9 }, (_, id) => ({ ...row, id })),
  );
  fireEvent.click(await screen.findByText("Next"));
  expect(screen.getAllByText("Example")).toHaveLength(1);
});
