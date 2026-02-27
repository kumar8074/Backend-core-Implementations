# For Connection to DB
from sqlmodel import SQLModel, create_engine
from dotenv import load_dotenv
import os

load_dotenv()

USERNAME = os.getenv("POSTGRES_USER")
PASSWORD = os.getenv("POSTGRES_PASSWORD")
DATABASE_NAME = os.getenv("POSTGRES_DB")
PORT= os.getenv("POSTGRES_PORT")  

DATABASE_URL = f'postgresql://{USERNAME}:{PASSWORD}@localhost:{PORT}/{DATABASE_NAME}'

engine = create_engine(DATABASE_URL)