# Website browser and load checks

The [website test workflow](../../.github/workflows/site-browser.yml) builds a static site, runs Nginx in an
isolated Docker network, and uses one Chromium container per browser persona. The personas cover desktop, narrow
desktop, and mobile layout and exercise the landing page, installation guide, screenshots, package links and
machine-readable SEO files. Responses and browser console errors fail the test.

The smoke script checks read-only HTTP methods, cache headers, conditional requests and missing pages. It issues
60 steady catalog requests, a bounded burst to check HTTP 429, and a follow-up request to confirm recovery. It
accepts only the local test origin and never sends load to the published website.
