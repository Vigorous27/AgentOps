import { test, expect } from "@playwright/test";
test("fixture to decision and history", async ({ page }, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const shot = async (name: string) => {
    await expect
      .poll(() =>
        page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      )
      .toBe(true);
    await page.screenshot({
      path: "../docs/screenshots/" + info.project.name + "-" + name + ".png",
      fullPage: true,
    });
  };
  await page.goto("/");
  await page.getByText("Explore demo").waitFor();
  await shot("landing");
  await page.getByText("Explore demo").click();
  await page.getByText("Checkout API").waitFor();
  await shot("dashboard");
  await page.getByText("New review").first().click();
  await page.getByText("Run review").click();
  await page.getByLabel("Search findings").fill("integer");
  await expect(page.getByText("Findings · 1")).toBeVisible();
  await page.locator(".results button").click();
  await page
    .getByLabel("Reviewer's note")
    .fill("Check bounds before conversion");
  await page.getByRole("button", { name: "Approve", exact: true }).click();
  await expect(page.locator(".tag")).toHaveText("Approved");
  await page.reload();
  await page.getByLabel("Search findings").fill("integer");
  await expect(page.locator(".tag")).toHaveText("Approved");
  await expect(page.getByLabel("Reviewer's note")).toHaveValue(
    "Check bounds before conversion",
  );
  await shot("review");
  await page.getByText("Reject", { exact: true }).click();
  await expect(page.locator(".tag")).toHaveText("Rejected");
  await page.getByText("Dashboard", { exact: true }).click();
  await expect(page.getByText("Checkout API")).toHaveCount(2);
  const result = await page.request.post("/api/v1/reviews", {
    headers: { "x-agentops": "1" },
    data: { code: "print(1)" },
  });
  expect(result.status()).toBe(403);
  await page.getByText("AI evaluation").click();
  await expect(page.getByText("Prompt v2")).toBeVisible();
  expect(errors).toEqual([]);
});
