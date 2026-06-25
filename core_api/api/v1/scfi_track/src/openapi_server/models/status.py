import enum

class Status(str, enum.Enum):
	ACTIVE = 'active'
	ARCHIVED = 'archived'