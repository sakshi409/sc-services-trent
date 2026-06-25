import enum

class TrendEnum(str, enum.Enum):
    ASC = "asc"
    DESC = "desc"
    FLAT = "flat"