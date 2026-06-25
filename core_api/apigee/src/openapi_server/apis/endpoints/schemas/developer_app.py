from typing import List, Optional, Union

from pydantic import BaseModel


class Attribute(BaseModel):
	name: str
	value: str

class ApiProductRef(BaseModel):
	apiproduct: str
	status: str

class Credential(BaseModel):
	apiProducts: List[ApiProductRef]
	attributes: List[Attribute]
	consumerKey: str
	consumerSecret: str
	expiresAt: str
	issuedAt: str
	scopes: List[str]
	statue: str

class CreateDeveloperApp(BaseModel):
	appId: Optional[str]
	attributes: Optional[List[Attribute]]
	callbackUrl: Optional[str]
	createdAt: Optional[str] 
	credentials: Optional[Credential]
	developerId: Optional[str]  
	lastModifiedAt: Optional[str] 
	name: str
	scopes: Optional[List[str]]
	status: Optional[str] 
	keyExpiresIn: Optional[str] 
	appFamily: Optional[str] 
	apiProducts: List[str]

class UpdateDeveloperApp(BaseModel):
	# appId: Optional[str]
	attributes: Optional[List[Attribute]]
	# callbackUrl: Optional[str]
	# createdAt: Optional[str] 
	credentials: Optional[Credential]
	# developerId: Optional[str]  
	# lastModifiedAt: Optional[str] 
	# name: str
	scopes: Optional[List[str]]
	status: Optional[str] 
	keyExpiresIn: Optional[str] 
	# appFamily: Optional[str] 
	apiProducts: Optional[List[str]]

class CreateAppRequest(BaseModel):
	name: str
	description: Optional[str]	
	apiProducts: List[str]	

class UpdateAppRequest(BaseModel):
	# consumerKey: str
	description: str	
	apiProducts: List[str]