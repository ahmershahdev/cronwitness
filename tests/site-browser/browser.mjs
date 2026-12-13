import assert from "node:assert/strict";
import { chromium } from "playwright";

assert.ok(process.env.SITE_URL, "Pass the website URL to the browser container");
const base = new URL(process.env.SITE_URL);
const name = process.env.BROWSER_PERSONA ?? "operator";
const viewports = {
  operator: { width: 1440, height: 900 },
  reviewer: { width: 1024, height: 768 },
  mobile: { width: 390, height: 844 },
};
assert.ok(viewports[name], "An identified browser persona is required");

const browser = await chromium.launch();
try {
  const context = await browser.newContext({ viewport: viewports[name] });
  await context.route("**/*", route =>
    new URL(route.request().url()).origin === base.origin ? route.continue() : route.abort()
  );
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("requestfailed", request => errors.push(request.failure()?.errorText ?? "Request failed"));
  const checkWidth = async () => {
    const fits = await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
    assert.ok(fits, "The page must fit the viewport");
  };

  assert.equal((await page.goto(base.href, { waitUntil: "networkidle" })).status(), 200);
  await page.getByRole("heading", { name: "Find completed jobs with missing output." }).waitFor();
  await checkWidth();
  const textStyles = await page.evaluate(() => ({
    headings: [...document.querySelectorAll("h1, h2")].map(node => getComputedStyle(node).userSelect),
    selection: getComputedStyle(document.querySelector(".intro"), "::selection").backgroundColor,
    scrollbar: getComputedStyle(document.documentElement).scrollbarWidth,
  }));
  assert.deepEqual(textStyles.headings, ["none", "none"]);
  assert.equal(textStyles.selection, "rgb(211, 196, 255)");
  assert.equal(textStyles.scrollbar, "thin");
  const footer = page.getByRole("contentinfo");
  assert.equal(await footer.getByRole("link", { name: "Syed Ahmer Shah" }).getAttribute("href"),
    "https://ahmershah.dev");
  assert.equal(await footer.getByRole("link", { name: "support@ahmershah.dev" }).getAttribute("href"),
    "mailto:support@ahmershah.dev");
  assert.match(await footer.innerText(), /© 2026 Syed Ahmer Shah/);
  const image = page.getByRole("img", { name: /Headlamp shows two completed exports/ });
  assert.ok(await image.evaluate(element => element.complete && element.naturalWidth > 0));
  assert.match(await page.getByRole("link", { name: "Browse the Helm chart" }).getAttribute("href"),
    /^https:\/\/artifacthub\.io\/packages\/helm\/cronwitness\/cronwitness$/);
  assert.ok(await page.locator('meta[property="og:image"]').getAttribute("content"));
  const homeSchema = JSON.parse(await page.locator('script[type="application/ld+json"]').textContent());
  assert.equal(homeSchema["@type"], "SoftwareApplication");
  await page.getByRole("link", { name: "Install CronWitness" }).click();
  await page.getByRole("heading", { name: "Install CronWitness" }).waitFor();
  assert.match(await page.locator("pre").innerText(), /helm upgrade --install cronwitness/);
  assert.equal(await page.locator("pre").evaluate(node => getComputedStyle(node).userSelect), "text");
  assert.match(await page.getByRole("link", { name: "Headlamp plugin on Artifact Hub" }).getAttribute("href"),
    /^https:\/\/artifacthub\.io\/packages\/headlamp\/cronwitness-headlamp\/cronwitness$/);
  const guideSchema = JSON.parse(await page.locator('script[type="application/ld+json"]').textContent());
  assert.equal(guideSchema["@type"], "BreadcrumbList");
  await checkWidth();
  if (name === "mobile") {
    await page.setViewportSize({ width: 320, height: 720 });
    await checkWidth();
  }
  await page.getByRole("navigation", { name: "Breadcrumb" }).getByRole("link", { name: "Home" }).click();
  await page.getByRole("heading", { name: "Find completed jobs with missing output." }).waitFor();
  await checkWidth();
  assert.equal(page.url(), base.href);
  for (const path of ["robots.txt", "sitemap.xml", "llms.txt", "llms-full.txt"]) {
    const response = await context.request.get(new URL(path, base).href);
    assert.equal(response.status(), 200, path);
    assert.ok((await response.text()).length > 10, path);
  }
  assert.deepEqual(errors, []);
  console.log(`${name}: home, screenshot, install guide, package links, breadcrumb and SEO passed`);
} finally {
  await browser.close();
}
