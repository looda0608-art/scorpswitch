#!/usr/bin/env python3
"""Static checks for the SCorpSwitch page and its GitHub Pages furniture.

    python3 check_static.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
passes, failures = 0, []


def check(name, ok, detail=""):
    global passes
    if ok:
        passes += 1
    else:
        failures.append(f"{name} {detail}".strip())


head = html.split("</head>")[0]
body = html.split("</head>", 1)[1]

# ---- document basics
check("doctype html", html.lstrip().lower().startswith("<!doctype html>"))
check("lang=en", '<html lang="en">' in html)
check("charset first", html.index('charset="utf-8"') < 200)
check("viewport meta", 'name="viewport"' in head)
check("single document title", len(re.findall(r"<title>", head)) == 1)
title = re.search(r"<title>(.*?)</title>", html).group(1)
check(f"title length {len(title)}", 30 <= len(title) <= 65, title)
desc = re.search(r'<meta name="description" content="(.*?)"', html).group(1)
check(f"description length {len(desc)}", 90 <= len(desc) <= 185, str(len(desc)))
check("canonical", 'rel="canonical" href="https://looda0608-art.github.io/scorpswitch/"' in head)
check("robots index,follow", 'name="robots" content="index,follow' in head)
for prop in ("og:type", "og:title", "og:description", "og:url", "og:site_name", "twitter:card"):
    check(f"{prop} present", f'property="{prop}"' in head or f'name="{prop}"' in head)
check("h1 once", html.count("<h1") == 1)

# ---- image / asset sanity: everything must be inline so the offline download works
check("no external stylesheet", "<link rel=\"stylesheet\"" not in html)
scripts = re.findall(r"<script[^>]*src=\"([^\"]+)\"", html)
check("only gtag is external", scripts == ["https://www.googletagmanager.com/gtag/js?id=G-T49T0RE5WC"], str(scripts))

# ---- GA4: same block as plancliff/cliffmap, inside <head>, just before </head>
ga4 = ('<!-- Google tag (gtag.js) -->\n'
       '<script async src="https://www.googletagmanager.com/gtag/js?id=G-T49T0RE5WC"></script>\n'
       '<script>\n'
       '  window.dataLayer = window.dataLayer || [];\n'
       '  function gtag(){dataLayer.push(arguments);}\n'
       "  gtag('js', new Date());\n"
       "  gtag('config', 'G-T49T0RE5WC');\n"
       '</script>')
check("GA4 block verbatim", ga4 in head)
check("GA4 config id", "gtag('config', 'G-T49T0RE5WC')" in head)
check("GA4 measurement id appears twice", head.count("G-T49T0RE5WC") == 2)
check("GA4 last thing in head", head.rstrip().endswith("</script>") and head.rstrip().endswith("gtag('config', 'G-T49T0RE5WC');\n</script>"))

# ---- JSON-LD
blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
check("one JSON-LD block", len(blocks) == 1)
ld = json.loads(blocks[0])
types = [n.get("@type") for n in ld["@graph"]]
check("JSON-LD graph types", types == ["WebApplication", "BreadcrumbList", "FAQPage"], str(types))
app = ld["@graph"][0]
check("JSON-LD url = canonical", app["url"] == "https://looda0608-art.github.io/scorpswitch/")
check("JSON-LD free offer", app["offers"]["price"] == "0")
faq_ld = ld["@graph"][2]["mainEntity"]
details = re.findall(r"<summary>(.*?)</summary>", html, re.S)
check(f"FAQ count matches details ({len(faq_ld)}/{len(details)})", len(faq_ld) == len(details))
check("FAQ questions match visible summaries",
      [q["name"] for q in faq_ld] == [re.sub(r"\s+", " ", d).strip() for d in details])

# ---- ids used by the script exist in the markup
engine = re.search(r"<script>\s*(\(function\(root\)\{.*?)</script>", html, re.S).group(1)
used = set(re.findall(r'\$\("([a-zA-Z0-9_]+)"\)', engine))
used |= set(re.findall(r'getElementById\("([a-zA-Z0-9_]+)"\)', engine))
declared = set(re.findall(r'id="([a-zA-Z0-9_-]+)"', html))
missing = sorted(used - declared)
check("every id the script looks up exists", not missing, str(missing))
for need in ("chart", "curveBox", "verdictCard", "tbody", "downloadBtn", "stateSel"):
    check(f"#{need} present", need in declared)

# ---- anchors
anchors = set(re.findall(r'href="#([a-zA-Z0-9_-]+)"', html))
check("anchors resolve", anchors <= declared, str(sorted(anchors - declared)))

# ---- legal / disclosure copy
check("disclaimer wording", "not tax, legal or accounting advice" in html)
check("liability wording", "limitation of liability" in html.lower())
check("no data leaves the browser claim", "nothing you type is sent anywhere" in html)
check("sources section", html.count('rel="noopener"') >= 5)
check("2026 figures in copy", "184,500" in html and "201,750" in html and "16,100" in html)

# ---- Pages furniture
for name, must in (("robots.txt", "Sitemap: https://looda0608-art.github.io/scorpswitch/sitemap.xml"),
                   ("sitemap.xml", "<loc>https://looda0608-art.github.io/scorpswitch/</loc>"),
                   ("404.html", "SCorpSwitch"),
                   (".nojekyll", None)):
    path = os.path.join(HERE, name)
    ok = os.path.exists(path)
    if ok and must:
        ok = must in open(path, encoding="utf-8").read()
    check(f"{name} ok", ok)

print(f"Static checks: {passes} passed, {len(failures)} failed")
for f in failures:
    print("  x " + f)
sys.exit(1 if failures else 0)
