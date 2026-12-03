import csv
import re
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlparse, urldefrag

import requests
from bs4 import BeautifulSoup

# JAYAKUMAR ASTROLOGY SEO AUDIT
WEBSITE_URL = "https://astrology-jayakumar.ai.studio/"
OUTPUT_FILE = "seo-report.csv"
MAX_PAGES = 100
TIMEOUT = 25

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; JayakumarSEOAudit/1.0)"
}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def is_internal(url):
    return urlparse(url).netloc == urlparse(WEBSITE_URL).netloc


def fetch(url):
    try:
        return SESSION.get(url, timeout=TIMEOUT)
    except requests.RequestException as exc:
        print(f"Could not fetch {url}: {exc}")
        return None


def sitemap_locations(xml_content):
    root = ET.fromstring(xml_content)
    return [
        element.text.strip()
        for element in root.iter()
        if element.tag.endswith("loc") and element.text
    ]


def get_sitemap_urls():
    candidates = [
        urljoin(WEBSITE_URL, "sitemap.xml"),
        urljoin(WEBSITE_URL, "sitemap_index.xml"),
    ]

    for sitemap_url in candidates:
        response = fetch(sitemap_url)
        if not response or response.status_code != 200:
            continue

        try:
            root = ET.fromstring(response.content)
            locations = sitemap_locations(response.content)

            if root.tag.endswith("sitemapindex"):
                collected = []
                for child_sitemap in locations:
                    child_response = fetch(child_sitemap)
                    if child_response and child_response.status_code == 200:
                        try:
                            collected.extend(
                                sitemap_locations(child_response.content)
                            )
                        except ET.ParseError:
                            print(f"Could not parse sitemap: {child_sitemap}")
                locations = collected

            urls = []
            for item in locations:
                clean_url, _ = urldefrag(item)
                if is_internal(clean_url):
                    urls.append(clean_url)

            if urls:
                print(f"Sitemap found: {sitemap_url}")
                return list(dict.fromkeys(urls))

        except ET.ParseError:
            print(f"Invalid sitemap: {sitemap_url}")

    return []


def discover_homepage_links():
    urls = [WEBSITE_URL]
    response = fetch(WEBSITE_URL)

    if not response or response.status_code != 200:
        return urls

    soup = BeautifulSoup(response.text, "html.parser")
    for link in soup.find_all("a", href=True):
        target = urljoin(WEBSITE_URL, link["href"])
        target, _ = urldefrag(target)

        if is_internal(target) and target not in urls:
            urls.append(target)

    return urls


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
        "SEO Issues": "",
    }
    issues = []

    response = fetch(url)
    if response is None:
        result["SEO Issues"] = "Fetch failed"
        return result

    result["Status"] = response.status_code
    if response.status_code != 200:
        issues.append(f"HTTP status {response.status_code}")
        result["SEO Issues"] = "; ".join(issues)
        return result

    soup = BeautifulSoup(response.text, "html.parser")

    # Title
    title_tag = soup.find("title")
    title = title_tag.get_text(" ", strip=True) if title_tag else ""
    result["Title"] = title
    result["Title Length"] = len(title)
    if not title:
        issues.append("Missing title")
    elif not 30 <= len(title) <= 60:
        issues.append("Review title length (suggested 30-60 characters)")

    # Meta description
    description_tag = soup.find(
        "meta", attrs={"name": re.compile(r"^description$", re.I)}
    )
    description = (
        description_tag.get("content", "").strip()
        if description_tag else ""
    )
    result["Meta Description"] = description
    result["Description Length"] = len(description)
    if not description:
        issues.append("Missing meta description")
    elif not 70 <= len(description) <= 160:
        issues.append("Review description length (suggested 70-160 characters)")

    # H1 headings
    h1_tags = soup.find_all("h1")
    result["H1 Count"] = len(h1_tags)
    result["H1"] = " | ".join(
        heading.get_text(" ", strip=True) for heading in h1_tags
    )
    if not h1_tags:
        issues.append("Missing H1")
    elif len(h1_tags) > 1:
        issues.append("More than one H1 (review page structure)")

    # Canonical URL
    canonical = soup.find(
        "link", attrs={"rel": re.compile(r"canonical", re.I)}
    )
    if canonical:
        result["Canonical"] = canonical.get("href", "")
    if not result["Canonical"]:
        issues.append("Missing canonical URL")

    # Robots directive
    robots = soup.find(
        "meta", attrs={"name": re.compile(r"^robots$", re.I)}
    )
    if robots:
        result["Robots"] = robots.get("content", "")
        if "noindex" in result["Robots"].lower():
            issues.append("Page contains noindex directive")

    # Images and ALT text
    images = soup.find_all("img")
    result["Images"] = len(images)
    result["Images Missing ALT"] = sum(
        1 for image in images if not image.get("alt", "").strip()
    )
    if result["Images Missing ALT"]:
        issues.append("One or more images missing ALT text")

    # Internal links
    internal_links = set()
    for link in soup.find_all("a", href=True):
        target = urljoin(url, link["href"])
        if is_internal(target):
            target, _ = urldefrag(target)
            internal_links.add(target)
    result["Internal Links"] = len(internal_links)

    # Visible text word count (rough estimate)
    for element in soup(["script", "style", "noscript"]):
        element.decompose()
    visible_text = soup.get_text(" ", strip=True)
    result["Word Count"] = len(re.findall(r"\S+", visible_text))
    if result["Word Count"] < 300:
        issues.append("Low text count; manually review useful page content")

    result["SEO Issues"] = (
        "; ".join(issues) if issues else "No basic issues detected"
    )
    return result


def main():
    print("JAYAKUMAR ASTROLOGY SEO AUDIT")
    print(f"Website: {WEBSITE_URL}")

    urls = get_sitemap_urls()
    if not urls:
        print("Sitemap unavailable or empty; checking homepage links.")
        urls = discover_homepage_links()

    urls = urls[:MAX_PAGES]
    if not urls:
        print("No pages could be discovered. Check website availability.")
        return

    print(f"Pages discovered: {len(urls)}")
    results = []

    for index, url in enumerate(urls, start=1):
        print(f"Auditing {index}/{len(urls)}: {url}")
        results.append(audit_page(url))

    fieldnames = list(results[0].keys())
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print("SEO AUDIT COMPLETED")
    print(f"Pages audited: {len(results)}")
    print(f"Report created: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
