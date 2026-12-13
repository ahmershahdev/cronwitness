import { expect, test } from "@playwright/test";

test("shows kind Witness verdicts, history, and the built-in CronJob panel", async ({
  page,
}) => {
  const context = process.env.CRONWITNESS_BROWSER_CONTEXT;
  const token = process.env.CRONWITNESS_BROWSER_TOKEN;
  if (!context || !token)
    throw new Error("The kind Headlamp fixture must be running");
  const cluster = `/c/${encodeURIComponent(context)}`;

  await page.goto(`${cluster}/cronwitness`);
  const listTitle = page.getByText("Witnessed CronJobs", { exact: true });
  const auth = page.getByRole("button", { name: "Authenticate" });
  await expect(listTitle.or(auth).first()).toBeVisible({ timeout: 45_000 });
  if (await auth.isVisible()) {
    await page.locator("#token").fill(token);
    await auth.click();
    await expect(auth).toBeHidden({ timeout: 20_000 });
    await page.goto(`${cluster}/cronwitness`);
  }
  await expect(listTitle).toBeVisible();
  const row = page
    .getByRole("row")
    .filter({ has: page.getByRole("link", { name: "test-export" }) });
  await expect(row.getByText("Contradicted", { exact: true })).toBeVisible();
  await row.getByRole("link", { name: "test-export" }).click();

  await expect(page.getByText("Output trend", { exact: true })).toBeVisible();
  await expect(page.getByRole("table", { name: "Run history" })).toBeVisible();
  await expect(
    page.getByText("Check details for test-export-silent-failure", {
      exact: true,
    })
  ).toBeVisible();
  await page.getByRole("button", { name: "test-export-healthy" }).click();
  await expect(
    page.getByText("Check details for test-export-healthy", { exact: true })
  ).toBeVisible();

  await page.goto(`${cluster}/cronjobs/default/test-export`);
  await expect(
    page.getByRole("link", { name: "test-export", exact: true })
  ).toBeVisible();
  await expect(page.getByText("Contradicted", { exact: true })).toBeVisible();
});
