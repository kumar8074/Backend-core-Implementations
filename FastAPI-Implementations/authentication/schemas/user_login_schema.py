from sqlmodel import SQLModel
from pydantic import Field

class UserLogin(SQLModel):
    username: str
    password: str = Field(min_length=5, max_length=72)