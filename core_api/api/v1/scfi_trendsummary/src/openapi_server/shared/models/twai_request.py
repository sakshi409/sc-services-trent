from sqlalchemy import String, Integer,ForeignKey, DateTime
from sqlalchemy.sql.schema import Column
from .database import Base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB

class ScTwaiSearchRequest(Base):
    __tablename__ = 'sc_twai_search_request'

    id = Column(Integer, primary_key=True, autoincrement=True)
    raw_request = Column(String, nullable=False)
    request_hash = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)

    owner_response = relationship("ScTwaiResponse", back_populates="owner_search")


class ScTwaiResponse(Base):
    __tablename__ = 'sc_twai_response'

    id = Column(Integer, primary_key=True, autoincrement=True)
    response_data = Column(JSONB, nullable=False)
    created_at = Column(DateTime, nullable=False)
    search_id = Column(Integer, ForeignKey('sc_twai_search_request.id'))

    owner_search = relationship("ScTwaiSearchRequest", back_populates="owner_response")

