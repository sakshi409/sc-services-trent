
from datetime import datetime, time
from typing import Optional, List
from pydantic import BaseModel, validator, parse_obj_as
import numpy as np
import pandas as pd
import re
import logging
from environments.develop import (
                PROJECT_ID,
				BQ_DATASET_ID
                )

class CruiseBooking(BaseModel):
    USE_CASE: int
    Note: Optional[str]
    SAILING_ID: str
    ID: int
    ORIG: str
    DEST: str
    ARRIVE_BY_DATE: datetime
    ARRIVE_BY_TIME: time
    RET_DATE: datetime
    DEP_AFTER_TIME: time
    NUM_PAX: Optional[int]
    CABIN_REQ: str
    TICKET_BY: Optional[datetime]
    CHG_BY: Optional[datetime]
    CURRENCY: Optional[str]
    BUDGET_PP: float
    PREF_CARRIERS: str
    OUT_CARRIER: Optional[str]
    OUT_FLT_NUM: Optional[str]
    OUT_FLT_DATE: Optional[datetime]
    RET_CARRIER: Optional[str]
    RET_FLT_NUM: Optional[str]
    RET_FLT_DATE: Optional[datetime]
    FARE: Optional[float]
    CABIN_BKD: Optional[str]
    DATE_BKD: Optional[datetime]
    DATE_TKTD: Optional[datetime]
    FARE_TKTD: Optional[float]
    CHG_FEE: Optional[float]
        
    @validator('NUM_PAX')
    def num_pax_must_be_positive(cls, value):
        if value <= 0:
            raise ValueError('Number of passengers must be positive')
        return value

    @validator('ARRIVE_BY_DATE', 'RET_DATE', 'OUT_FLT_DATE', 'RET_FLT_DATE', pre=True)
    def parse_dates(cls, value):
        if isinstance(value, datetime):
            return value
        return datetime.strptime(value, '%Y-%m-%d')

    @validator('ARRIVE_BY_TIME', 'DEP_AFTER_TIME')
    def time_must_be_within_hours(cls, value):
        if value < time(0, 0) or value > time(23, 59):
            raise ValueError('Time must be within hours (00:00-23:59)')
        return value

    @validator('FARE', 'FARE_TKTD','BUDGET_PP', pre=True)
    def parse_fare(cls, value):
        if value is not None:
            if value < 0.0:
                raise ValueError('Fare cannot be negative')
        return value

    @validator('NUM_PAX', 'FARE', 'FARE_TKTD', pre=True)
    def fare_per_person(cls, value, values):
        fare = values.get('FARE') or values.get('FARE_TKTD')
        if fare is not None and values.get('NUM_PAX') is not None:
            fare_per_person = fare / values['NUM_PAX']
            if fare_per_person < 0.0:
                raise ValueError('Fare per person must be positive')
        return value

    @validator('DATE_TKTD', 'DATE_BKD', 'OUT_FLT_DATE', 'RET_FLT_DATE')
    def ticketing_must_follow_booking(cls, value, values):
        if value is not None and values.get('DATE_BKD') is not None:
            if value < values['DATE_BKD']:
                raise ValueError('Ticketing date cannot be earlier than booking date')
        return value
    
    @validator('CABIN_REQ')
    def cabin_req_validator(cls, value):
        if value is None:
            raise ValueError('CABIN_REQ cannot be null')
        elif value not in ['Y', 'W', 'J', 'F']:
            raise ValueError('CABIN_REQ must be one of Y, W, J, F')
        return value
    
    @validator('CURRENCY')
    def currency_validator(cls, value):
        if value is not None:
            if not isinstance(value, str):
                raise TypeError('CURRENCY must be a string')
            if value != 'USD':
                raise ValueError('CURRENCY must be USD')
        return value

    

def Preprocessing(df):
    df['OUT_CARRIER'].replace('--', '', inplace=True)
    df.replace('--', np.nan, inplace=True)
    df = df.iloc[:, :30]
    df = df.rename(columns={'BUDGET (pp)': 'BUDGET_PP', 'SAILING ID': 'SAILING_ID'})
                                        
    date_cols = ['ARRIVE_BY_DATE', 'RET_DATE', 'TICKET_BY', 'CHG_BY', 'OUT_FLT_DATE', 'RET_FLT_DATE', 'DATE_BKD', 'DATE_TKTD']
    for col in date_cols:
        df[col] = pd.to_datetime(df[col])

    price_cols = ['BUDGET_PP','FARE', 'FARE_TKTD', 'CHG_FEE']
    for col in price_cols:
        #df[col] = (df[col].str.replace('$', '', regex = True).str.replace(',', '',regex = True).str.replace(' ', '',)).astype(float)
        df[col] = df[col].apply(lambda x: re.sub(r'[^\d.-]+', '', str(x)) if isinstance(x, (str, bytes)) else np.nan).astype(float)

    def assign_use_case(row):
        if row[['DATE_TKTD', 'FARE_TKTD', 'CHG_FEE']].notnull().all():
            return 3
        elif row[['DATE_TKTD', 'FARE_TKTD']].notnull().all() and row['CHG_FEE'].isnull():
            return 4
        elif row[['OUT_CARRIER', 'OUT_FLT_NUM', 'RET_CARRIER', 'RET_FLT_NUM', 'RET_FLT_DATE', 'FARE', 'CABIN_BKD', 'DATE_BKD']].notnull().all():
            return 2
        else:
            return 1

    df.insert(0, 'USE_CASE', df.apply(assign_use_case, axis=1))

    if 'Note' not in df.columns:
        df['Note'] = None
    
    if 'CURRENCY' not in df.columns:
        df['CURRENCY'] = 'USD'

    return df
        