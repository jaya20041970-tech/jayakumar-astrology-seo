
import csv
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

SITE = "https://astrology-jayakumar.ai.studio/"
SITEMAP = SITE + "sitemap.xml"

class SEOParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.in_title = False
        self.description = ""
        self.canonical = ""
        self.h1 = ""
        self.in_h1 = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "title":
            self.in_title = True
        elif tag == "h1":
            self.in_h1 = True
        elif tag == "meta" and attrs.get("name", "").lower() == "description":
            self.description = attrs.get("content", "")
        elif tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
            self.canonical = attrs.get("href", "")

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "h1":
            self.in_h1 = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.in_h1:
            self.h1 += data

def get_page_urls():
    try:
        req = urllib.request.Request(
            SITEMAP,
            headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            root = ET.fromstring(response.read())

        return [
            item.text.strip()
            for item in root.iter()
            if item.tag.endswith("loc") and item.text
        ]
    except Exception as error:
        print("Sitemap could not be read:", error)
        return [SITE]

results = []

for url in get_page_urls():
    row = {
        "URL": url,
        "Status": "",
        "Title": "",
        "Meta Description": "",
        "Canonical": "",
        "H1": "",
        "Notes": ""
    }

    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            html = response.read().decode("utf-8", errors="replace")
            row["Status"] = response.status

        parser = SEOParser()
        parser.feed(html)

        row["Title"] = parser.title.strip()
        row["Meta Description"] = parser.description.strip()
        row["Canonical"] = parser.canonical.strip()
        row["H1"] = parser.h1.strip()

        missing = []
        if not row["Title"]:
            missing.append("Missing title")
        if not row["Meta Description"]:
            missing.append("Missing meta description")
        if not row["Canonical"]:
            missing.append("Missing canonical")
        if not row["H1"]:
            missing.append("Missing H1")

        row["Notes"] = "; ".join(missing) if missing else "Basic checks passed"

    except Exception as error:
        row["Notes"] = str(error)

    results.append(row)
    print(url, row["Status"], row["Notes"])

with open("seo-report.csv", "w", newline="", encoding="utf-8-sig") as file:
    writer = csv.DictWriter(file, fieldnames=results[0].keys())
    writer.writeheader()
    writer.writerows(results)

print("SEO audit completed. Report: seo-report.csv")
