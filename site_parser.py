from bs4 import BeautifulSoup
import re
from datetime import datetime

# -------------------------
# Field synonyms / mapping
# -------------------------
FIELD_MAP = {
    "person_name": ["owner", "defendant", "plaintiff", "party", "name", "bidder", "customer", "seller"],
    "address": ["address", "site address", "property location", "property", "location", "addr"],
    "parcel_id": ["parcel", "parcel id", "parcel#", "apn", "property id", "pin"],
    "case_number": ["case", "case number", "case no", "docket"],
    "bid_start": ["starting bid", "initial bid", "opening bid", "start bid", "opening amount", "initial amount"],
    "current_bid": ["current bid", "bid", "highest bid", "highest offer", "current offer"],
    "final_price": ["sold price", "final bid", "winning bid", "sale price", "sold for"],
    "surplus": ["surplus", "excess funds", "overage", "surplus funds"],
    "state_name": ["state", "county", "jurisdiction"],
    "id": ["id", "auction id", "lot", "lot #", "lot number"]
}

# Pre-compile helpful regex patterns
MONEY_RE = re.compile(r'[-\d,]*\d+\.\d+|[-\d,]*\d+')
PARCEL_RE = re.compile(r'([A-Za-z0-9\-_.]+)')

def parse_money(s):
    if s is None:
        return None
    s = str(s)
    m = MONEY_RE.search(s.replace('$', '').replace('USD',''))
    if not m:
        return None
    try:
        return float(m.group(0).replace(',', ''))
    except:
        return None

def normalize_header_text(h):
    """Return normalized header token (lower, stripped)"""
    if not h:
        return ""
    return re.sub(r'\s+', ' ', h.replace('\n', ' ')).strip().lower()

def header_to_field(header_text):
    """Map a header text to a standard field using synonyms in FIELD_MAP."""
    h = normalize_header_text(header_text)
    # exact token matching by words
    for std_field, synonyms in FIELD_MAP.items():
        for s in synonyms:
            if re.search(r'\b' + re.escape(s.lower()) + r'\b', h):
                return std_field
    # additional heuristics
    if "owner" in h or "name" in h:
        return "person_name"
    if "address" in h or "location" in h:
        return "address"
    if "parcel" in h or "apn" in h or "pin" in h:
        return "parcel_id"
    if "case" in h or "docket" in h:
        return "case_number"
    if "start" in h and "bid" in h:
        return "bid_start"
    if "opening" in h and "bid" in h:
        return "bid_start"
    if "final" in h or "sold" in h or "winning" in h:
        return "final_price"
    if "surplus" in h or "excess" in h or "overage" in h:
        return "surplus"
    return None

# -------------------------
# Parsers
# -------------------------

def parse_html_table(html, source_name, source_url):
    """
    Parse the largest table on the page using header-based mapping.
    Returns list of normalized dicts.
    """
    soup = BeautifulSoup(html, "lxml")
    tables = soup.select("table")
    if not tables:
        return []
    # pick the table with maximum rows
    best_table = max(tables, key=lambda t: len(t.select("tr")))
    # get headers (thead or first row)
    headers = []
    thead = best_table.select_one("thead")
    if thead:
        headers = [th.get_text(" ", strip=True) for th in thead.select("th")]
    else:
        first_row = best_table.select_one("tr")
        if first_row:
            headers = [th.get_text(" ", strip=True) for th in first_row.select("th")]
            # if headers not found, maybe first row uses td as header labels
            if not headers:
                headers = [td.get_text(" ", strip=True) for td in first_row.select("td")]

    # map header index -> field name
    header_map = {}
    for idx, h in enumerate(headers):
        field = header_to_field(h)
        if field:
            header_map[idx] = field

    rows_out = []
    # iterate rows (skip header row if it is used)
    for tr in best_table.select("tr"):
        # skip header row if it was used
        tds = tr.select("td")
        if not tds:
            continue
        row_cells = [td.get_text(" ", strip=True) for td in tds]
        record = {
            "source_name": source_name,
            "source_url": source_url,
            "remote_id": None,
            "person_name": None,
            "address": None,
            "parcel_id": None,
            "case_number": None,
            "bid_start": None,
            "current_bid": None,
            "final_price": None,
            "surplus": None,
            "state_name": None,
            "extra_json": {"row_cells": row_cells}
        }
        # populate mapped fields
        for idx, val in enumerate(row_cells):
            field = header_map.get(idx)
            if not field:
                continue
            if field in ("bid_start", "current_bid", "final_price", "surplus"):
                parsed_val = parse_money(val)
                record[field] = parsed_val
            else:
                record[field] = val.strip() if val else None
                if field == "parcel_id":
                    record["remote_id"] = val.strip()
        # some heuristics for missing common fields:
        # if current_bid empty but money exists in row, use first money as current
        if record["current_bid"] is None:
            for c in row_cells:
                p = parse_money(c)
                if p is not None:
                    record["current_bid"] = p
                    break
        rows_out.append(record)
    return rows_out

def parse_generic_by_text(html, source_name, source_url):
    """
    Heuristic parser for JS-generated or list-based pages.
    Looks for common auction item blocks and extracts text / money patterns.
    """
    soup = BeautifulSoup(html, "lxml")
    results = []
    # Try common container selectors (extendable)
    containers = soup.select(".auctionItem, .auctionRow, .event, .calendarItem, .list-item, .result, .row")
    if not containers:
        # fallback to scanning paragraphs or divs
        containers = soup.find_all(["div", "li", "p"], limit=200)
    for c in containers:
        text = c.get_text(" | ", strip=True)
        if not text or len(text) < 10:
            continue
        record = {
            "source_name": source_name,
            "source_url": source_url,
            "remote_id": None,
            "person_name": None,
            "address": None,
            "parcel_id": None,
            "case_number": None,
            "bid_start": None,
            "current_bid": None,
            "final_price": None,
            "surplus": None,
            "state_name": None,
            "extra_json": {"raw_text": text}
        }
        # extract parcel or apn
        pid = None
        for key in ["parcel", "apn", "pin", "parcel id"]:
            m = re.search(rf"{key}[:#\s]*([A-Za-z0-9\-_.]+)", text, re.I)
            if m:
                pid = m.group(1)
                record["parcel_id"] = pid
                record["remote_id"] = pid
                break
        # find money values
        moneys = re.findall(r'[$]?\d{1,3}(?:,\d{3})*(?:\.\d+)?', text)
        if moneys:
            # heuristics: last is final price if words like sold/final present
            last_money = moneys[-1]
            record["final_price"] = parse_money(last_money)
            # find first money as starting or current depending on words
            if len(moneys) > 1:
                record["current_bid"] = parse_money(moneys[-2])
            elif moneys:
                record["current_bid"] = parse_money(moneys[0])
        # name/address heuristics
        # if there's ' - ' split
        if ' - ' in text:
            parts = text.split(' - ', 2)
            if len(parts) >= 2:
                record["person_name"] = parts[0][:500]
                record["address"] = parts[1][:1000]
        # fallbacks: look for Name: and Address:
        mname = re.search(r'(?:Owner|Name|Plaintiff|Defendant)[:\s]+([A-Za-z0-9 \,\.#\-]+)', text, re.I)
        if mname and not record["person_name"]:
            record["person_name"] = mname.group(1).strip()[:500]
        maddr = re.search(r'(?:Address|Location|Property)[:\s]+([A-Za-z0-9 \,\.#\-]+)', text, re.I)
        if maddr and not record["address"]:
            record["address"] = maddr.group(1).strip()[:1000]
        results.append(record)
    return results

def parse_page(html, source_name, source_url):
    """
    Master parser:
    - Try Broward-style fixed table first (accurate, field-specific)
    - If fails, fallback to generic auto-mapping
    """
    soup = BeautifulSoup(html, "lxml")

    # Try to detect Broward-style table
    table = soup.find("table", {"class": "dataTable"})
    if table:
        print("[INFO] Using Broward fixed parser...")
        rows = []
        for tr in table.select("tbody tr"):
            cols = tr.find_all("td")
            if len(cols) < 10:
                continue

            try:
                row = {
                    "remote_id": cols[1].get_text(strip=True),   # Case
                    "case_number": cols[1].get_text(strip=True),
                    "state_name": cols[2].get_text(strip=True),  # County
                    "extra_json": {
                        "Type": cols[3].get_text(strip=True),
                        "Status": cols[4].get_text(strip=True),
                        "Assessed": cols[8].get_text(strip=True),
                        "Start Date": cols[11].get_text(strip=True)
                    },
                    "surplus": parse_money(cols[5].get_text(strip=True)),
                    "bid_start": parse_money(cols[6].get_text(strip=True)),
                    "current_bid": parse_money(cols[7].get_text(strip=True)),
                    "final_price": parse_money(cols[8].get_text(strip=True)),
                    "person_name": cols[9].get_text(strip=True),
                    "address": cols[10].get_text(strip=True),
                    "parcel_id": cols[0].get_text(strip=True),   # Auction ID
                    "source_name": source_name,
                    "source_url": source_url,
                }
                rows.append(row)
            except Exception as e:
                print("Row parse error:", e)
                continue

        if rows:
            print(f"[INFO] Parsed {len(rows)} rows using fixed parser.")
            return rows

    # If Broward style not found, fallback to your auto-table parser
    rows = parse_html_table(html, source_name, source_url)
    if rows:
        print(f"[INFO] Parsed {len(rows)} rows using generic table parser.")
        return rows

    # Final fallback — generic text block parser
    rows = parse_generic_by_text(html, source_name, source_url)
    print(f"[INFO] Parsed {len(rows)} rows using generic text parser.")
    return rows

