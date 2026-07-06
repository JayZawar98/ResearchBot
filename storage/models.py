from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from sqlalchemy.orm import declarative_base
import datetime

Base = declarative_base()

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    item_hash = Column(String, unique=True, index=True, nullable=False) # For dedup
    source = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    # Core report fields
    domain = Column(String)
    issue_identified = Column(String)
    justification = Column(String)
    proposed_solution = Column(String)
    existing_alternatives = Column(String)
    differentiation = Column(String)
    requirements = Column(String)
    scalability = Column(String)
    
    confidence_score = Column(Float)
    signal_type = Column(String) # 'gap' or 'trend'
    
    # Status
    status = Column(String, index=True) # 'sent', 'queued', 'pending', 'discarded'
    
    # Store references as JSON string for simplicity in SQLite
    references_json = Column(String) 
