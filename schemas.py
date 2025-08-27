from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class TokenBase(BaseModel):
    exp: datetime
    sub: str

class TokenUser(BaseModel):
    id: str
    uname: str
    role:str

class UserTokenData(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"