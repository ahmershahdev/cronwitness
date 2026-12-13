import argparse
import base64
import hashlib
import json
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "docs" / "assets"
REPOSITORY = "https://github.com/ahmershahdev/cronwitness"
DESCRIPTION = "Verify the files, database rows, and HTTP results your Kubernetes CronJobs produce."


def build(output: Path, base: str) -> None:
    origin = urlsplit(base)
    local = origin.hostname in {"127.0.0.1", "localhost"}
    if (
        (origin.scheme != "https" and not (local and origin.scheme == "http"))
        or not origin.hostname
        or origin.username is not None
        or origin.query
        or origin.fragment
    ):
        raise ValueError("Site URL must be an HTTPS URL or an HTTP loopback URL")
    base = base.rstrip("/")
    prefix = origin.path.rstrip("/")
    host = f"{origin.scheme}://{origin.netloc}"
    output.mkdir(parents=True, exist_ok=True)
    (output / "assets").mkdir(exist_ok=True)
    layout = Template((HERE / "layout.html").read_text(encoding="utf-8"))

    def asset(source: Path) -> str:
        content = source.read_bytes()
        digest = hashlib.sha256(content).hexdigest()[:16]
        name = f"{source.stem}.{digest}{source.suffix}"
        (output / "assets" / name).write_bytes(content)
        return f"{prefix}/assets/{name}"

    style = asset(HERE / "style.css")
    logo = asset(ASSETS / "cronwitness-logo.png")
    history = asset(ASSETS / "cronwitness-run-history.png")
    breadcrumb = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "CronWitness", "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": "Installation", "item": base + "/guide/"},
        ],
    }
    application = {
        "@type": "SoftwareApplication",
        "name": "CronWitness",
        "description": DESCRIPTION,
        "applicationCategory": "DeveloperApplication",
        "operatingSystem": "Kubernetes",
        "url": base + "/",
        "image": host + logo,
        "sameAs": [REPOSITORY],
        "license": "https://www.apache.org/licenses/LICENSE-2.0",
        "author": {"@type": "Person", "name": "Syed Ahmer Shah", "url": "https://ahmershah.dev"},
        "offers": {"@type": "Offer", "price": 0, "priceCurrency": "USD"},
    }
    pages = [
        ("", "CronWitness | Kubernetes CronJob Verification", DESCRIPTION, "home", application),
        (
            "guide/",
            "Install CronWitness | Helm and Headlamp Setup",
            "Install the CronWitness Helm chart and view scheduled job outcomes in Headlamp.",
            "guide",
            breadcrumb,
        ),
    ]
    for route, title, description, template, structured_data in pages:
        page_dir = output / route
        page_dir.mkdir(exist_ok=True)
        schema = json.dumps({"@context": "https://schema.org", **structured_data})
        schema = schema.replace("<", r"\u003c")
        script_hash = base64.b64encode(hashlib.sha256(schema.encode()).digest()).decode()
        csp = (
            "default-src 'none'; base-uri 'none'; form-action 'none'; "
            f"style-src 'self'; img-src 'self'; script-src 'sha256-{script_hash}'"
        )
        body = Template((HERE / f"{template}.html").read_text(encoding="utf-8")).substitute(
            base=escape(prefix), history=escape(history)
        )
        page = layout.substitute(
            title=escape(title),
            description=escape(description),
            url=escape(base + "/" + route),
            base=escape(prefix),
            robots="noindex" if local else "index, follow",
            csp=escape(csp),
            logo=escape(logo),
            style=escape(style),
            og_image=escape(host + history),
            schema=schema,
            body=body,
        )
        (page_dir / "index.html").write_text(page, encoding="utf-8")

    locations = "\n".join(f"  <url><loc>{escape(base)}/{route}</loc></url>" for route, *_ in pages)
    sitemap = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    (output / "sitemap.xml").write_text(sitemap + locations + "\n</urlset>\n", encoding="utf-8")
    robots = "Disallow: /\n" if local else f"Allow: /\nSitemap: {base}/sitemap.xml\n"
    (output / "robots.txt").write_text("User-agent: *\n" + robots, encoding="utf-8")
    index = (
        f"# CronWitness\n\n> {DESCRIPTION}\n\n"
        f"- [Installation]({base}/guide/)\n"
        f"- [Full documentation]({base}/llms-full.txt)\n"
        f"- [Source repository]({REPOSITORY})\n"
    )
    (output / "llms.txt").write_text(index, encoding="utf-8")
    docs = ("README.md", "docs/install.md", "docs/headlamp.md", "docs/demo.md", "SECURITY.md")
    full = "\n\n".join((ROOT / doc).read_text(encoding="utf-8").strip() for doc in docs)
    (output / "llms-full.txt").write_text(index + "\n" + full + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    options = parser.parse_args()
    destination = (ROOT / "dist" / "site").resolve()
    if not destination.is_relative_to(ROOT):
        parser.error("Site output must stay inside the checkout")
    build(destination, options.url)
