from sqlalchemy import String, Date, Integer,ForeignKey, DateTime,UniqueConstraint,Float
from sqlalchemy.sql.schema import Column
from .database import Base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import ARRAY



class SearchRequest(Base):
    __tablename__ = "search_request"
    id = Column(Integer, primary_key=True)
    agg_level = Column(String, nullable=False)
    origin = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    departure_date = Column(Date, nullable=False)
    search_class = Column(ARRAY(String), nullable=False)
    carrier = Column(ARRAY(String), nullable=True)
    min_stops = Column(Integer, nullable=True )
    max_stops = Column(Integer, nullable=True)
    user_id = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    status = Column(String, nullable=False) 
    is_one_way = Column(Integer, nullable=True)
    return_date = Column(Date, nullable=True )
    page = Column(Integer, nullable=False)
    size = Column(Integer, nullable=False)
    locale = Column(String,nullable = False)
    model_version = Column(Float, nullable = False)
    app = Column(String, nullable=True, default='app')
    include_summary = Column(String, nullable=True, default=False)
    __table_args__ = (UniqueConstraint("agg_level","origin","destination","departure_date","search_class","carrier","min_stops"
    ,"max_stops","user_id","status","is_one_way","return_date","page","size","locale","model_version","app",name="temp_name"),)

    scfi_price_response = relationship("ScfiPriceResponse", back_populates="owner_price")
    scfi_score_response = relationship("ScfiScoreResponse", back_populates="owner_score")
    scfi_trend_response = relationship("ScfiTrendResponse", back_populates="owner_trend")
    scfi_all_product_response = relationship("ScfiAllProductResponse", back_populates="owner_all_product")
    scfi_trend_summary_response = relationship("ScfiTrendSummaryResponse", back_populates="owner_trend_summary")
    scfi_trend_availability_response = relationship("scfiTrendAvailabilityResponse", back_populates="owner_trend_availability")

class ScfiPriceResponse(Base):
    __tablename__ = "scfi_price_response"
    id = Column(Integer,primary_key=True)
    response_data=Column(String,nullable=False)
    created_at = Column(DateTime, nullable=False)
    user_id = Column(String,nullable = False)
    app = Column(String, nullable=True, default='app')
    search_id=Column(Integer, ForeignKey('search_request.id'))

    owner_price = relationship("SearchRequest", back_populates="scfi_price_response")

class ScfiScoreResponse(Base):
    __tablename__ = "scfi_score_response"
    id = Column(Integer,primary_key=True)
    response=Column(String,nullable=False)
    created_at = Column(DateTime, nullable=False)
    user_id = Column(String,nullable = False)
    app = Column(String, nullable=True, default='app')
    search_id=Column(String, ForeignKey('search_request.id'))

    owner_score = relationship("SearchRequest", back_populates="scfi_score_response")

class ScfiTrendResponse(Base):
    __tablename__ = "scfi_trend_response"
    id = Column(Integer,primary_key=True)
    response=Column(String,nullable=False)
    created_at = Column(DateTime, nullable=False)
    user_id = Column(String,nullable = False)
    app = Column(String, nullable=True, default='app')
    search_id=Column(String, ForeignKey('search_request.id'))

    owner_trend = relationship("SearchRequest", back_populates="scfi_trend_response")

class ScfiTrendSummaryResponse(Base):
    __tablename__ = "scfi_trend_summary_response"
    id = Column(Integer,primary_key=True)
    response=Column(String,nullable=False)
    created_at = Column(DateTime, nullable=False)
    user_id = Column(String,nullable = False)
    app = Column(String, nullable=True, default='app')
    search_id=Column(String, ForeignKey('search_request.id'))
    
    owner_trend_summary = relationship("SearchRequest", back_populates="scfi_trend_summary_response")


class ScfiAllProductResponse(Base):
    __tablename__ = "scfi_all_product_response"
    id = Column(Integer,primary_key=True)
    price_response_data=Column(String,nullable=False)
    score_response_data=Column(String,nullable=False)
    trend_response_data=Column(String,nullable=False)
    summary_response_data=Column(String,nullable=False)
    created_at = Column(DateTime, nullable=False)
    user_id = Column(String,nullable = False)
    app = Column(String, nullable=True, default='app')
    search_id=Column(String, ForeignKey('search_request.id'))
    
    owner_all_product = relationship("SearchRequest", back_populates="scfi_all_product_response")
    
class scfiTrendAvailabilityResponse(Base):
    __tablename__ = 'scfi_trend_availability_response'

    id = Column(Integer,primary_key=True)
    response=Column(String,nullable=False)
    created_at = Column(DateTime, nullable=False)
    user_id = Column(String,nullable = False)
    app = Column(String, nullable=True, default='app')
    search_id=Column(String, ForeignKey('search_request.id'))
    
    owner_trend_availability = relationship("SearchRequest", back_populates="scfi_trend_availability_response")
