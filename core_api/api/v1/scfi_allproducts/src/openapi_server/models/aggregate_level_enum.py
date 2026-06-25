import enum

class AggregateLevelEnum(str, enum.Enum):
    MARKET = 'market'
    AIRLINE = 'airline'