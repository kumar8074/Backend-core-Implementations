# Contains the database schema. Table Name, Column Name, Data Type, Constraints, etc.
from sqlmodel import SQLModel, Field
from datetime import datetime, timezone
from typing import Optional

class Users(SQLModel, table=True): #classname will be considered as table name in lowercase
    id: Optional[int] = Field(default=None, primary_key=True, index=True) # Auto-incrementing primary key, unique identifier for each user, Here None means while creating the object in python don't supply an ID, let database generate it
    username: str = Field(unique=True, index=True) # Unique username for login, indexed for faster queries
    hashed_password: str # Store hashed password, not nullable
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc)) # Timestamp of user creation, defaults
    
    

