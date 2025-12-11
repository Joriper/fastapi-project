from pydantic import BaseModel
from typing import Any, Dict,List,Optional
from datetime import datetime

class CreateObject(BaseModel):
    version:str
    types: str
    rule_name:str
    chaining_list:Optional[List[str]] = []
    data:Dict

class UpdateObject(BaseModel):
    version:str
    types: str
    data:Dict

class CreateSchema(BaseModel):
    types:str
    version:str
    details:Dict

class CreateRule(BaseModel):
    rule_name:str
    event:str
    version:str
    types:str
    condition:Dict
    action:str

class EventVersioning(BaseModel):
    name:str
    version:str
    created_at:datetime
    snapshot:str
