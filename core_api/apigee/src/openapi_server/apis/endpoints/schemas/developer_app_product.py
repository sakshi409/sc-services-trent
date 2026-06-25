from typing import List, Optional, Union
from pydantic import BaseModel, constr

class UpdateAppProductRequest(BaseModel):
	consumerKey: str
	apiProduct: str
	action: constr(regex="^(approve|revoke)$")
