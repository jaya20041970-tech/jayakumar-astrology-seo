
import requests
import csv
import re
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

# ==========================================
# JAYAKUMAR ASTROLOGY - SEO AUDIT
# ==========================================

WEBSITE_URL = "https://astrology-jayakumar.ai.studio/"
SITEMAP_URL = urljoin(WEBSITE_URL, "sitemap.xml")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; JayakumarSEOAudit/1.0)"
}

TIMEOUT = 25
OUTPUT_FILE = "seo-report.csv"


def get_sitemap_urls():
    urls = []

    try:
        response = requests.get(
            SITEMAP_URL,
            headers=HEADERS,
            timeout=TIMEOUT
        )
        response.raise_for_status()

        root = ET.fromstring(response.content)

        namespace = ""
        if root.tag.startswith("{"):
            namespace = root.tag.split("}")[0] + "}"

        # Sitemap index support
        if root.tag.endswith("sitemapindex"):
            for sitemap in root.findall(
                f"{namespace}sitemap/{namespace}loc"
            ):
                sitemap_url = sitemap.text.strip()
                sub_response = requests.get(
                    sitemap_url,
                    headers=HEADERS,
                    timeout=TIMEOUT
                )
                sub_response.raise_for_status()

                sub_root = ET.fromstring(sub_response.content)
                for loc in sub_root.iter():
                    if loc.tag.endswith("loc") and loc.text:
                        urls.append(loc.text.strip())

        else:
            for loc in root.iter():
                if loc.tag.endswith("loc") and loc.text:
                    urls.append(loc.text.strip())

    except Exception as error:
        print("Sitemap Error:", error)

    return list(dict.fromkeys(urls))


def audit_page(url):
    result = {
        "URL": url,
        "Status": "",
        "Title": "",
        "Title Length": 0,
        "Meta Description": "",
        "Description Length": 0,
        "H1": "",
        "H1 Count": 0,
        "Canonical": "",
        "Robots": "",
        "Images": 0,
        "Images Missing ALT": 0,
        "Internal Links": 0,
        "Word Count": 0,
        "SEO Issues": ""
    }

    issues = []

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=TIMEOUT
        )

        result["Status"] = response.status_code

        if response.status_code != 200:
            issues.append("Page status is not 200")

        soup = BeautifulSoup(response.text, "html.parser")

        # Title
        title = soup.title.get_text(strip=True) if soup.title else ""
        result["Title"] = title
        result["Title Length"] = len(title)

        if not title:
            issues.append("Missing title")
        elif len(title) < 30 or len(title) > 60:
            issues.append("Review title length")

        # Meta Description
        description_tag = soup.find(
            "meta",
            attrs={"name": re.compile("^description$", re.I)}
        )

        description = ""
        if description_tag:
            description = description_tag.get("content", "").strip()

        result["Meta Description"] = description
        result["Description Length"] = len(description)

        if not description:
            issues.append("Missing meta description")
        elif len(description) < 70 or len(description) > 160:
            issues.append("Review description length")

        # H1
        h1_tags = soup.find_all("h1")
        result["H1 Count"] = len(h1_tags)
        result["H1"] = " | ".join(
            h.get_text(" ", strip=True) for h in h1_tags
        )

        if len(h1_tags) == 0:
            issues.append("Missing H1")
        elif len(h1_tags) > 1:
            issues.append("Multiple H1 headings")

        # Canonical
        canonical = soup.find(
            "link",
            attrs={"rel": re.compile("canonical", re.I)}
        )

        if canonical:
            result["Canonical"] = canonical.get("href", "")

        if not result["Canonical"]:
            issues.append("Missing canonical URL")

        # Robots
        robots = soup.find(
            "meta",
            attrs={"name": re.compile("^robots$", re.I)}
        )

        if robots:
            result["Robots"] = robots.get("content", "")

        # Images
        images = soup.find_all("img")
        result["Images"] = len(images)

        missing_alt = [
            img for img in images
            if not img.get("alt", "").strip()
        ]

        result["Images Missing ALT"] = len(missing_alt)

        if missing_alt:
            issues.append("Images missing ALT text")

        # Internal links
        domain = urlparse(WEBSITE_URL).netloc

        internal_links = set()

        for link in soup.find_all("a", href=True):
            absolute_url = urljoin(url, link["href"])
            parsed = urlparse(absolute_url)

            if parsed.netloc == domain:
                internal_links.add(absolute_url.split("#")[0])

        result["Internal Links"] = len(internal_links)

        # Word count
        for element in soup([
            "script", "style", "noscript",
            "header", "footer", "nav"
        ]):
            element.decompose()

        text_content = soup.get_text(" ", strip=True)
        words = re.findall(r"\S+", text_content)

        result["Word Count"] = len(words)

        if len(words) < 300:
            issues.append("Low visible text content - review manually")

        result["SEO Issues"] = (
            "; ".join(issues) if issues else "No basic issues detected"
        )

    except Exception as error:
        result["SEO Issues"] = "Audit Error: " + str(error)

    return result


def main():
    print("JAYAKUMAR ASTROLOGY SEO AUDIT STARTED")

    urls = get_sitemap_urls()

    if not urls:
        print("No sitemap URLs found.")
        print("Please check sitemap.xml and website access.")
        return

    print("Total URLs found:", len(urls))

    results = []

    for index, url in enumerate(urls, start=1):
        print(f"Auditing {index}/{len(urls)}: {url}")
        results.append(audit_page(url))

    fieldnames = [
        "URL",
        "Status",
        "Title",
        "Title Length",
        "Meta Description",
        "Description Length",
        "H1",
        "H1 Count",
        "Canonical",
        "Robots",
        "Images",
        "Images Missing ALT",
        "Internal Links",
        "Word Count",
        "SEO Issues"
    ]

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as csvfile:

        writer = csv.DictWriter(
            csvfile,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(results)

    print("--------------------------------")
    print("SEO AUDIT COMPLETED")
    print("Pages audited:", len(results))
    print("Report:", OUTPUT_FILE)
    print("--------------------------------")


if __name__ == "__main__":
    main()
