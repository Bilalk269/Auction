import time
import traceback
from datetime import datetime
import requests
from sqlalchemy.exc import IntegrityError

from config import SITES, HEADERS
from models import Auction, SessionLocal, init_db
from site_parser import parse_page, parse_money
from sqlalchemy.orm import Session

# Selenium
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def get_html_requests(url, timeout=20):
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return r.text

def get_html_selenium(url, wait_time=3):
    # make sure chromedriver is installed and matches Chrome
    options = Options()
    # Use new headless flag if available
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument(f"user-agent={HEADERS.get('User-Agent')}")
    driver = webdriver.Chrome(options=options)
    try:
        driver.get(url)
        time.sleep(wait_time)
        return driver.page_source
    finally:
        driver.quit()

def upsert_auctions(rows, source_name, source_url):
    db = SessionLocal()
    count = 0
    for r in rows:
        try:
            remote_id = r.get("remote_id") or r.get("parcel_id") or r.get("case_number")
            # build/upsert
            if remote_id:
                existing = db.query(Auction).filter(Auction.source_name==source_name, Auction.remote_id==remote_id).first()
            else:
                existing = None

            if existing:
                # update most useful fields (only overwrite if new value present)
                for f in ["person_name","address","parcel_id","case_number","bid_start","current_bid","final_price","surplus","state_name"]:
                    v = r.get(f)
                    if v:
                        if f in ("bid_start","current_bid","final_price","surplus"):
                            try:
                                setattr(existing, f, float(v))
                            except:
                                setattr(existing, f, getattr(existing, f))
                        else:
                            setattr(existing, f, v[:1000] if isinstance(v, str) else v)
                # merge extra_json
                ex = existing.extra_json or {}
                newex = r.get("extra_json") or {}
                try:
                    ex.update(newex)
                    existing.extra_json = ex
                except:
                    existing.extra_json = newex
                existing.scraped_at = datetime.utcnow()
                db.add(existing)
            else:
                a = Auction(
                    source_url = source_url,
                    source_name = source_name,
                    remote_id = remote_id,
                    person_name = (r.get("person_name") or "")[:500],
                    address = (r.get("address") or "")[:1000],
                    parcel_id = r.get("parcel_id"),
                    case_number = r.get("case_number"),
                    bid_start = r.get("bid_start"),
                    current_bid = r.get("current_bid"),
                    final_price = r.get("final_price"),
                    surplus = r.get("surplus"),
                    state_name = r.get("state_name"),
                    extra_json = r.get("extra_json") or {},
                    scraped_at = datetime.utcnow()
                )
                db.add(a)
            db.commit()
            count += 1
        except IntegrityError:
            db.rollback()
        except Exception as e:
            db.rollback()
            print("Error upserting:", e)
    db.close()
    return count

def parse_and_store(html, site):
    rows = parse_page(html, site["name"], site["url"])
    n = upsert_auctions(rows, site["name"], site["url"])
    print(f"[{datetime.utcnow().isoformat()}] Stored {n} rows for {site['name']}")
    return n

def scrape_site(site):
    try:
        print(f"[{datetime.utcnow().isoformat()}] Scraping {site['name']} - {site['url']} (mode={site.get('mode')})")
        html = None
        if site.get("mode","requests") == "requests":
            html = get_html_requests(site["url"])
        else:
            html = get_html_selenium(site["url"])
        parse_and_store(html, site)
    except Exception as e:
        print(f"Error scraping {site['url']}: {e}")
        traceback.print_exc()

def run_once_all():
    for site in SITES:
        try:
            scrape_site(site)
            time.sleep(2)  # polite pause
        except Exception as e:
            print("Site loop error:", e)

if __name__ == "__main__":
    init_db()
    print("Initial run...")
    run_once_all()
