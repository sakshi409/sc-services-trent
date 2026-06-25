from sqlalchemy import String, Date, Integer,ForeignKey, DateTime,UniqueConstraint,Float
from sqlalchemy.sql.schema import Column
from .database import Base

class ScCurrencyLookup(Base):
    __tablename__ = 'sc_currency_lookup'
    id = Column(Integer, primary_key=True, autoincrement=True)
    currency_exchange_rates = Column(String, nullable=False)
    created_at = Column(DateTime,nullable=False)