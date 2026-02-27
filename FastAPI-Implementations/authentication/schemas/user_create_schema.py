from sqlmodel import SQLModel
from pydantic import Field

class UserCreate(SQLModel):
    username: str
    password: str = Field(min_length=5, max_length=72)