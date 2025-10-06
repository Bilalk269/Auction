from sqlalchemy import (
    Column, Integer, String, DECIMAL, DateTime, JSON, UniqueConstraint, create_engine
)
from sqlalchemy.orm import declarative_base, sessionmaker
import datetime
from config import DB_URI

Base = declarative_base()

class Auction(Base):
    __tablename__ = "auctions"
    __table_args__ = (UniqueConstraint("source_name", "remote_id", name="u_source_remote"),)
    id = Column(Integer, primary_key=True)
    source_url = Column(String(1000))
    source_name = Column(String(255))
    remote_id = Column(String(255))        # id from source page if available
    person_name = Column(String(500))
    address = Column(String(1000))
    parcel_id = Column(String(255))
    case_number = Column(String(255))
    bid_start = Column(DECIMAL(18,2))
    current_bid = Column(DECIMAL(18,2))
    final_price = Column(DECIMAL(18,2))
    surplus = Column(DECIMAL(18,2))
    state_name = Column(String(255))
    extra_json = Column(JSON)
    scraped_at = Column(DateTime, default=datetime.datetime.utcnow)

# DB init
engine = create_engine(DB_URI, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    init_db()
    print("DB tables created/verified.")
