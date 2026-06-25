from typing import List, Optional, Union
from pydantic import BaseModel, constr

class DeleteAppKeyRequest(BaseModel):
	consumerKey: str

class CreateAppKeyRequest(BaseModel):
	consumerKey: str
	consumerSecret: str

class UpdateApiProductRequest(BaseModel):
	apiProducts: List[str]
