from flask import Flask, request, render_template, redirect, url_for, session, jsonify
from models import Auction, SessionLocal, init_db
from config import ADMIN_USER, ADMIN_PASS, SCRAPE_INTERVAL_SECONDS
from apscheduler.schedulers.background import BackgroundScheduler
from scrapper import run_once_all
from sqlalchemy import desc

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = "replace-with-a-strong-secret"  # change later

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username")
        p = request.form.get("password")
        if u == ADMIN_USER and p == ADMIN_PASS:
            session["logged_in"] = True
            return redirect(url_for("index"))
        return render_template("login.html", error="Invalid credentials")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

def require_login(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*a, **kw)
    return wrapper

@app.route("/")
@require_login
def index():
    return render_template("index.html")

@app.route("/api/auctions")
@require_login
def api_auctions():
    q = request.args.get("q")
    state = request.args.get("state")
    min_price = request.args.get("min_price", type=float)
    max_price = request.args.get("max_price", type=float)
    limit = request.args.get("limit", default=50, type=int)
    offset = request.args.get("offset", default=0, type=int)

    db = SessionLocal()
    query = db.query(Auction)
    if q:
        like = f"%{q}%"
        query = query.filter((Auction.person_name.ilike(like)) | (Auction.address.ilike(like)) | (Auction.case_number.ilike(like)))
    if state:
        query = query.filter(Auction.state_name == state)
    if min_price is not None:
        query = query.filter(Auction.current_bid >= min_price)
    if max_price is not None:
        query = query.filter(Auction.current_bid <= max_price)
    total = query.count()
    rows = query.order_by(desc(Auction.scraped_at)).offset(offset).limit(limit).all()
    data = [{
        "id": r.id,
        "person_name": r.person_name,
        "address": r.address,
        "parcel_id": r.parcel_id,
        "case_number": r.case_number,
        "bid_start": float(r.bid_start) if r.bid_start else None,
        "current_bid": float(r.current_bid) if r.current_bid else None,
        "final_price": float(r.final_price) if r.final_price else None,
        "surplus": float(r.surplus) if r.surplus else None,
        "state_name": r.state_name,
        "source_url": r.source_url,
        "scraped_at": r.scraped_at.isoformat() if r.scraped_at else None
    } for r in rows]
    db.close()
    return jsonify({"total": total, "rows": data})

if __name__ == "__main__":
    init_db()
    scheduler = BackgroundScheduler()
    scheduler.add_job(run_once_all, "interval", seconds=SCRAPE_INTERVAL_SECONDS, id="scrape_job", replace_existing=True)
    scheduler.start()
    print("Scheduler started; scraping every", SCRAPE_INTERVAL_SECONDS, "seconds.")
    app.run(host="0.0.0.0", port=5000, debug=True)
