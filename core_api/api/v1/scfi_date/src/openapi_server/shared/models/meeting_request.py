from sqlalchemy import String, Date, Integer,ForeignKey, DateTime,UniqueConstraint,Float
from sqlalchemy.sql.schema import Column
from .database import Base
from sqlalchemy.orm import relationship

class ScFlightSearch(Base):
    __tablename__ = 'sc_flight_search'
    id = Column(Integer, primary_key=True, autoincrement=True)
    raw_request = Column(String, nullable=False)
    request_hash = Column(String, nullable=False)
    created_at = Column(DateTime,nullable=False)
    user_id = Column(String, nullable=False)
    app = Column(String, nullable=False)

    owner_responses = relationship("ScFlightResponse", back_populates="owner_search")


class ScFlightResponse(Base):
    __tablename__ = 'sc_flight_response'

    id = Column(Integer, primary_key=True, autoincrement=True)
    response_data = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    user_id = Column(String, nullable=False)
    app = Column(String, nullable=False)
    search_id = Column(Integer, ForeignKey('sc_flight_search.id'))

    owner_search = relationship("ScFlightSearch", back_populates="owner_responses")

