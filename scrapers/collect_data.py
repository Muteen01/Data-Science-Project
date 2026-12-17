"""
DropAlert PK - respectful data collector
Run: python scrapers/collect_data.py --config scrapers/sources.json
The script checks robots.txt before fetching each URL, uses a slow request rate,
caches HTML responses, and never bypasses logins/CAPTCHAs/paywalls.

IMPORTANT:
- Review each site's current Terms of Service and robots.txt yourself.
- PriceOye's published Fair Usage Policy warns against bots/automated tools.
  Therefore PriceOye is DISABLED by default. Do not enable without written permission.
- Generic extraction is a starting point, not a guarantee that a site layout is parsed.
  Inspect extracted fields and document source-specific selectors before submission.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, random, re, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urljoin
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CACHE = ROOT / "cache"
RAW.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)

FIELDS = [
    "Observation_Date","Brand","Model_Name","RAM_GB","Storage_GB","Battery_mAh",
    "Camera_MP","Display_Size_Inch","Network_5G","Phone_Age_Days",
    "Current_Price_PKR","Price_Change_7d","Price_Change_30d",
    "Days_Since_Last_Change","Price_Segment","Seller_Count",
    "USD_PKR_Rate","USD_PKR_Change_30d","Month","Sale_Season","Data_Source",
    "Source_URL","Availability","Old_Price_PKR","Currency"
]

def cache_path(url: str) -> Path:
    return CACHE / (hashlib.sha256(url.encode()).hexdigest() + ".html")

def robots_allowed(url: str, user_agent: str) -> bool:
    parts = urlparse(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    rp = RobotFileParser()
    rp.set_url(robots_url)
    try:
        # Read robots explicitly using requests so errors can be reported.
        r = requests.get(robots_url, headers={"User-Agent": user_agent}, timeout=15)
        if r.status_code >= 400:
            print(f"[ROBOTS UNKNOWN] {robots_url} returned {r.status_code}; skipping conservatively.")
            return False
        rp.parse(r.text.splitlines())
        return rp.can_fetch(user_agent, url)
    except requests.RequestException as exc:
        print(f"[ROBOTS ERROR] {robots_url}: {exc}; skipping conservatively.")
        return False

def fetch_html(url: str, user_agent: str, timeout: int = 25) -> str | None:
    cp = cache_path(url)
    if cp.exists():
        return cp.read_text(encoding="utf-8", errors="replace")
    if not robots_allowed(url, user_agent):
        print(f"[SKIP] robots permission not confirmed: {url}")
        return None
    time.sleep(random.uniform(2.5, 5.0))
    try:
        r = requests.get(url, headers={"User-Agent": user_agent}, timeout=timeout)
        if r.status_code in (401, 403, 429):
            print(f"[STOP] HTTP {r.status_code}; not retrying/bypassing: {url}")
            return None
        r.raise_for_status()
        cp.write_text(r.text, encoding="utf-8")
        return r.text
    except requests.RequestException as exc:
        print(f"[ERROR] {url}: {exc}")
        return None

def digits_price(value):
    if value is None: return None
    m = re.search(r"[\d,]+(?:\.\d+)?", str(value).replace("٫", "."))
    if not m: return None
    try: return float(m.group(0).replace(",", ""))
    except ValueError: return None

def first_text(node, selectors):
    for sel in selectors:
        el = node.select_one(sel)
        if el:
            val = el.get("content") or el.get_text(" ", strip=True)
            if val: return val
    return None

def extract_product_nodes(soup):
    # Schema.org Product JSON-LD, followed by common card patterns.
    products = []
    for tag in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(tag.string or tag.get_text())
            candidates = data if isinstance(data, list) else [data]
            for obj in candidates:
                if isinstance(obj, dict) and obj.get("@type") == "Product":
                    products.append(("jsonld", obj))
                if isinstance(obj, dict) and isinstance(obj.get("@graph"), list):
                    products.extend(("jsonld", x) for x in obj["@graph"]
                                    if isinstance(x, dict) and x.get("@type") == "Product")
        except (json.JSONDecodeError, TypeError):
            continue
    if products:
        return products
    for node in soup.select('[class*="product"], [class*="phone"], [itemtype*="Product"]'):
        name = first_text(node, ['[itemprop="name"]','h2','h3','a[title]'])
        price = first_text(node, ['[itemprop="price"]','[class*="price"]','[data-price]'])
        if name and price:
            products.append(("node", node))
    return products

def product_record(kind, obj, source, url, observed):
    if kind == "jsonld":
        name = obj.get("name")
        brand_obj = obj.get("brand", {})
        brand = brand_obj.get("name") if isinstance(brand_obj, dict) else brand_obj
        offers = obj.get("offers", {})
        if isinstance(offers, list): offers = offers[0] if offers else {}
        price = offers.get("price") if isinstance(offers, dict) else None
        availability = offers.get("availability") if isinstance(offers, dict) else None
        seller_count = None
    else:
        name = first_text(obj, ['[itemprop="name"]','h2','h3','a[title]'])
        brand = None
        price = first_text(obj, ['[itemprop="price"]','[class*="price"]','[data-price]'])
        availability = first_text(obj, ['[class*="stock"]','[class*="availability"]'])
        seller_count = None
    if not name: return None
    name = re.sub(r"\s+", " ", str(name)).strip()
    brand = str(brand).strip() if brand else (name.split()[0] if name else None)
    price_num = digits_price(price)
    # Derive RAM/storage only when explicitly present in the model title.
    ram = re.search(r"(\d{1,2})\s*GB\s*RAM", name, re.I)
    storage = re.search(r"(\d{2,4})\s*GB(?:\s|$)", name, re.I)
    return {
        "Observation_Date": observed, "Brand": brand, "Model_Name": name,
        "RAM_GB": int(ram.group(1)) if ram else None,
        "Storage_GB": int(storage.group(1)) if storage else None,
        "Battery_mAh": None, "Camera_MP": None, "Display_Size_Inch": None,
        "Network_5G": None, "Phone_Age_Days": None, "Current_Price_PKR": price_num,
        "Price_Change_7d": None, "Price_Change_30d": None,
        "Days_Since_Last_Change": None, "Price_Segment": None,
        "Seller_Count": seller_count, "USD_PKR_Rate": None,
        "USD_PKR_Change_30d": None, "Month": int(observed[5:7]),
        "Sale_Season": None, "Data_Source": source, "Source_URL": url,
        "Availability": availability, "Old_Price_PKR": None, "Currency": "PKR"
    }

def collect_source(source, config, user_agent):
    if not config.get("enabled", False):
        print(f"[DISABLED] {source}")
        return []
    rows = []
    for url in config.get("urls", []):
        html = fetch_html(url, user_agent)
        if not html: continue
        soup = BeautifulSoup(html, "html.parser")
        observed = datetime.now(timezone.utc).astimezone().date().isoformat()
        for kind, obj in extract_product_nodes(soup):
            row = product_record(kind, obj, source, url, observed)
            if row and row["Current_Price_PKR"] is not None:
                rows.append(row)
        print(f"[OK] {source}: extracted {len(rows)} priced records so far.")
    return rows

def write_csv(rows, path):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT/"scrapers"/"sources.json"))
    ap.add_argument("--user-agent", default="DropAlertPKAcademicResearch/1.0 (contact: add-your-email)")
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    all_rows = []
    for source, settings in cfg.items():
        all_rows.extend(collect_source(source, settings, args.user_agent))
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = RAW / f"raw_phone_prices_{stamp}.csv"
    write_csv(all_rows, out)
    # Append a source-run manifest for provenance.
    manifest = RAW / "collection_manifest.csv"
    new_file = not manifest.exists()
    with manifest.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["run_timestamp","output_file","records","sources_enabled"])
        if new_file: w.writeheader()
        w.writerow({"run_timestamp": datetime.now().isoformat(timespec="seconds"),
                    "output_file": out.name, "records": len(all_rows),
                    "sources_enabled": ";".join(k for k,v in cfg.items() if v.get("enabled"))})
    print(f"\nSaved {len(all_rows)} genuine extracted rows to {out}")
    if len(all_rows) < 2500:
        print("NOTICE: minimum 2,500 records NOT met. Continue scheduled snapshots or obtain approved historical data.")
if __name__ == "__main__":
    main()
