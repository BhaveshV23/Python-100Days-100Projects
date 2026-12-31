import argparse
import csv
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


@dataclass
class Item:
    title: str
    price_or_meta: str
    url: str


def fetch_html(url: str, timeout: int = 15) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; CustomInterestScraper/1.0; +https://example.local)",
        "Accept-Language": "en-US,en;q=0.9",
    }
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()
    return response.text


def parse_items(html: str, base_url: str) -> list[Item]:
    """
    Default parser tuned for Books to Scrape (a public sandbox for scraper testing).
    Adjust the CSS selectors here for your own target site.
    """
    soup = BeautifulSoup(html, "html.parser")
    items: list[Item] = []

    for card in soup.select("article.product_pod"):
        link = card.select_one("h3 a")
        price = card.select_one(".price_color")
        if not link:
            continue

        title = (link.get("title") or link.get_text(strip=True)).strip()
        href = urljoin(base_url, link.get("href", ""))
        meta = price.get_text(strip=True) if price else ""

        items.append(Item(title=title, price_or_meta=meta, url=href))

    return items


def scrape_pages(
    start_url: str,
    max_pages: int = 3,
    delay_seconds: float = 1.0,
) -> list[Item]:
    seen_urls: set[str] = set()
    collected: list[Item] = []
    current_url: str | None = start_url

    for page_num in range(1, max_pages + 1):
        if not current_url:
            break

        print(f"[{page_num}/{max_pages}] Fetching {current_url}")
        html = fetch_html(current_url)
        page_items = parse_items(html, current_url)

        for item in page_items:
            if item.url not in seen_urls:
                seen_urls.add(item.url)
                collected.append(item)

        # Follow "next" pagination link if present
        soup = BeautifulSoup(html, "html.parser")
        next_link = soup.select_one("li.next a")
        current_url = urljoin(current_url, next_link["href"]) if next_link and next_link.get("href") else None

        if current_url and page_num < max_pages:
            time.sleep(delay_seconds)

    return collected


def save_results(items: list[Item], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = [asdict(item) for item in items]

    json_path = out_dir / "items.json"
    json_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")

    csv_path = out_dir / "items.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "price_or_meta", "url"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} unique items to {json_path} and {csv_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Custom web scraper for topics you care about.")
    parser.add_argument(
        "--url",
        default="https://books.toscrape.com/",
        help="Starting page URL",
    )
    parser.add_argument("--pages", type=int, default=2, help="Maximum pages to crawl")
    parser.add_argument("--delay", type=float, default=1.0, help="Delay between requests in seconds")
    parser.add_argument("--out", type=Path, default=Path("output"), help="Output directory")
    args = parser.parse_args()

    items = scrape_pages(start_url=args.url, max_pages=args.pages, delay_seconds=args.delay)
    save_results(items, args.out)


if __name__ == "__main__":
    main()