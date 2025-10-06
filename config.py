import os

# MySQL connection: update with your username/password/host/dbname or set env var DB_URI
DB_URI = os.getenv(
    "DB_URI",
    "mysql+pymysql://root:Bilal12345!@localhost:3306/auctiondb"
)

# Scrape every N seconds (set to 300 = 5 minutes by default)
SCRAPE_INTERVAL_SECONDS = int(os.getenv("SCRAPE_INTERVAL_SECONDS", "300"))

HEADERS = {
    "User-Agent": os.getenv("USER_AGENT", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AuctionScraper/1.0")
}

# admin credentials (as requested)
ADMIN_USER = os.getenv("ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("ADMIN_PASS", "behindmyface4321")

# Sites to scrape; change mode to "requests" or "selenium" per site
SITES = [
    {"name":"broward_deedauction", "url":"https://broward.deedauction.net/", "mode":"selenium"},
    {"name":"fresno_calendar", "url":"https://fresnocounty.california.taxdefaultsale.com/index.cfm?zaction=user&zmethod=calendar&selCalDate=%7Bts%20%272025%2D03%2D01%2000%3A00%3A00%27%7D", "mode":"requests"},
    {"name":"sanfrancisco_mytaxsale", "url":"https://sanfrancisco.mytaxsale.com/", "mode":"selenium"},
    {"name":"sbcounty_mytaxsale", "url":"https://sbcounty.mytaxsale.com/", "mode":"selenium"},
    {"name":"sdttc_mytaxsale", "url":"https://sdttc.mytaxsale.com/", "mode":"selenium"},
    {"name":"sacramento_mytaxsale", "url":"https://sacramento.mytaxsale.com/", "mode":"selenium"},
    {"name":"solano_mytaxsale", "url":"https://solano.mytaxsale.com/", "mode":"selenium"},
    {"name":"octaxauction", "url":"https://octaxauction.mytaxsale.com/", "mode":"selenium"},
    {"name":"taxdeeds_charlotte", "url":"https://taxdeeds.charlotteclerk.com/", "mode":"requests"},
    {"name":"cttaxsales", "url":"https://cttaxsales.com/upcoming-tax-sales/", "mode":"requests"},
    {"name":"tax-sale_info", "url":"https://www.tax-sale.info/auctions", "mode":"requests"},
    {"name":"miamidade_realforeclose", "url":"https://miamidade.realforeclose.com/index.cfm?zaction=USER&zmethod=CALENDAR", "mode":"requests"},
    {"name":"charlotte_realforeclose", "url":"https://charlotte.realforeclose.com/index.cfm?zaction=USER&zmethod=CALENDAR", "mode":"requests"},
    {"name":"manatee_realforeclose", "url":"https://manatee.realforeclose.com/index.cfm?zaction=USER&zmethod=CALENDAR", "mode":"requests"},
    {"name":"okeechobee_realforeclose", "url":"https://okeechobee.realforeclose.com/index.cfm?zaction=USER&zmethod=CALENDAR", "mode":"requests"},
    {"name":"stlucie_realforeclose", "url":"https://stlucie.realforeclose.com/index.cfm?zaction=USER&zmethod=CALENDAR", "mode":"requests"},
    {"name":"walton_realforeclose", "url":"https://walton.realforeclose.com/index.cfm?zaction=USER&zmethod=CALENDAR", "mode":"requests"},
    {"name":"weld_realtaxdeed", "url":"https://weld.treasurersdeedsale.realtaxdeed.com/index.cfm?zaction=AUCTION&zmethod=PREVIEW&AuctionDate=06/11/2025", "mode":"requests"}
]
