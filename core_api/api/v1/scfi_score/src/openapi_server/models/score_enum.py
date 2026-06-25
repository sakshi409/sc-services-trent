import enum

class ScoreEnum(str, enum.Enum):
	LOW = 'low'
	HIGH = 'high'
	RISKY = 'risky'