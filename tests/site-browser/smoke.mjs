import assert from "node:assert/strict";
import { setTimeout } from "node:timers/promises";

assert.ok(process.env.SITE_URL, "Pass the isolated website URL to the smoke container");
const base = new URL(process.env.SITE_URL);
assert.ok(["cronwitness-site-preview", "127.0.0.1", "localhost"].includes(base.hostname),
  "Load checks require an isolated test origin");
const request = (path, options) => fetch(new URL(path, base), options);
const root = await request("");
assert.equal(root.status, 200);
assert.equal(root.headers.get("x-content-type-options"), "nosniff");
assert.equal(root.headers.get("content-security-policy"), "frame-ancestors 'none'");
assert.equal(root.headers.get("cache-control"), "no-cache");
const html = await root.text();
const css = html.match(/href="([^"]+)"[^>]*>\s*<script type="application\/ld\+json"/)?.[1];
assert.match(css ?? "", /\.[a-f0-9]{16}\.css$/);
const stylesheet = await request(css);
assert.equal(stylesheet.status, 200);
assert.match(stylesheet.headers.get("cache-control") ?? "", /immutable/);
const etag = root.headers.get("etag");
assert.ok(etag);
assert.equal((await request("", { headers: { "if-none-match": etag } })).status, 304);
assert.equal((await request("missing-page")).status, 404);
assert.equal((await request("", { method: "POST" })).status, 403);

const samples = [];
for (let round = 0; round < 20; round += 1) {
  const started = performance.now();
  await Promise.all(["", "guide/", "robots.txt"].map(async path => {
    const start = performance.now();
    const response = await request(path);
    assert.equal(response.status, 200);
    await response.arrayBuffer();
    samples.push(performance.now() - start);
  }));
  await setTimeout(Math.max(0, 160 - (performance.now() - started)));
}
await setTimeout(1000);
const burst = await Promise.all(Array.from({ length: 64 }, async () => {
  const response = await request("robots.txt");
  await response.arrayBuffer();
  return response.status;
}));
assert.ok(burst.includes(429), "The request limit should trip in the burst");
assert.ok(burst.every(status => status === 200 || status === 429));
await setTimeout(1200);
assert.equal((await request("guide/")).status, 200);
samples.sort((left, right) => left - right);
console.log(JSON.stringify({
  steadyRequests: samples.length, steadyP95Milliseconds: Math.round(samples[56]),
  burstRequests: burst.length, denied: burst.filter(status => status === 429).length, recovered: true,
}));
