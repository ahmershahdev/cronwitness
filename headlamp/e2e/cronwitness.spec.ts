import { expect, test } from "@playwright/test";

test("shows kind Witness verdicts, history, and the built-in CronJob panel", async ({
  page,
}, testInfo) => {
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
  await expect(page.getByRole("region", { name: "Witness overview" })).toBeVisible();
  const row = page
    .getByRole("row")
    .filter({ has: page.getByRole("link", { name: /^test-export/ }) });
  await expect(row.getByText("Contradicted", { exact: true })).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath("headlamp-overview.png"), fullPage: true, animations: "disabled" });
  const search = page.getByRole("textbox", { name: "Search witnessed CronJobs" });
  await search.fill("job-does-not-exist");
  await expect(row).toHaveCount(0);
  await expect(page.getByText("No witnessed CronJobs match these filters.")).toBeVisible();
  await page.getByRole("button", { name: "Clear filters" }).click();
  await expect(row).toBeVisible();
  await page.getByRole("combobox", { name: "Output verdict" }).click();
  await page.getByRole("option", { name: "Confirmed", exact: true }).click();
  await expect(row).toHaveCount(0);
  await page.getByRole("combobox", { name: "Output verdict" }).click();
  await page.getByRole("option", { name: "Contradicted", exact: true }).click();
  await expect(row).toBeVisible();
  await row.getByRole("link", { name: "test-export" }).click();

  await page.setViewportSize({ width: 1280, height: 1160 });
  const trend = page.getByRole("region", { name: "Output trend" });
  await expect(trend.locator(".recharts-line-curve")).toBeVisible();
  await expect(page.getByRole("table", { name: "Run history" })).toBeVisible();
  const latest = page.getByRole("region", { name: "Latest recorded run" });
  await expect(latest.getByText("Complete", { exact: true })).toBeVisible();
  await expect(latest.getByText("Contradicted", { exact: true })).toBeVisible();
  await expect(
    page.getByText("Check details for test-export-silent-failure", {
      exact: true,
    })
  ).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath("headlamp-details.png"), fullPage: true, animations: "disabled" });
  await page.getByRole("button", { name: "test-export-healthy" }).click();
  await expect(
    page.getByText("Check details for test-export-healthy", { exact: true })
  ).toBeVisible();

  await page.screenshot({ path: testInfo.outputPath("headlamp-confirmed.png"), fullPage: true, animations: "disabled" });
  await page.getByRole("link", { name: "Witnessed CronJobs" }).click();
  await expect(listTitle).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByRole("columnheader", { name: "Latest verdict" })).toBeVisible();
  await expect(page.getByRole("columnheader", { name: "Namespace" })).toHaveCount(0);
  await expect(row.getByText("Contradicted", { exact: true })).toBeInViewport();
  await page.setViewportSize({ width: 1280, height: 1160 });

  await page.goto(`${cluster}/cronjobs/default/test-export`);
  await expect(
    page.getByRole("link", { name: "test-export", exact: true })
  ).toBeVisible();
  await expect(page.getByText("Contradicted", { exact: true })).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath("headlamp-cronjob.png"), fullPage: true, animations: "disabled" });
});
