import os
import sys
import uvicorn
from sqlmodel import Session, select, SQLModel
from fastapi import FastAPI, Depends, HTTPException, Response, Cookie
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import Annotated
import uuid
import json

current_file_path = os.path.abspath(__file__)
project_root = os.path.abspath(os.path.join(current_file_path, "../../.."))
if project_root not in sys.path:
    sys.path.append(project_root)
    
from authentication.schemas.user_create_schema import UserCreate
from authentication.schemas.user_login_schema import UserLogin
from authentication.utils.auth_utils import hash_password, verify_password
from authentication.db.factory import engine
from authentication.models.users import Users
from authentication.services.redis.redis_client import redis_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create database tables
    SQLModel.metadata.create_all(engine)
    yield
    # Shutdown: Optional cleanup can be done here
    
app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # tighten this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
    
def get_session():
    with Session(engine) as session:
        yield session
        
db_depndency = Annotated[Session, Depends(get_session)]


#------------------------------- Registration Endpoint -------------------------------
@app.post("/register")
def register(user: UserCreate, db: db_depndency):
    new_user = Users(
        username=user.username,
        hashed_password=hash_password(user.password)
    )
    
    db.add(new_user)
    
    try:
        db.commit()
        db.refresh(new_user)
        return f"User {new_user.username} registered successfully!"
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail="Username already exists")
    
#------------------------------- Login Endpoint -------------------------------

SESSION_TTL = 60 * 60 * 24  # 24 hours

@app.post("/login")
def login(user: UserLogin, db: db_depndency, response: Response):
    statement = select(Users).where(Users.username == user.username)
    db_user = db.exec(statement).first()
    
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    session_id = str(uuid.uuid4())
    session_key = f"session:{session_id}"
    
    redis_client.setex(
        session_key,
        SESSION_TTL, 
        json.dumps({"user_id": db_user.id})
    )
    
    # Reverse index: Track all sessions belonging to this user
    redis_client.sadd(f"user_sessions:{db_user.id}", session_key)
    redis_client.expire(f"user_sessions:{db_user.id}", SESSION_TTL)
    
    response.set_cookie(
        key="session_id", 
        value=session_id, 
        httponly=True, 
        secure=False, # Set to True in production with HTTPS
        samesite="lax",
    )
    return f"User {db_user.username} logged in successfully!"

#-------------------------------- Session Validation Endpoint --------------------------------
# Dependency that reads the session cookie and validates it against Redis, and returns the current user
def get_current_user(db: db_depndency, session_id: str = Cookie(None)):
    if not session_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    session_data = redis_client.get(f"session:{session_id}")
    if not session_data:
        raise HTTPException(status_code=401, detail="Session Expired or Invalid session")
    
    user_id = json.loads(session_data)["user_id"]
    user=db.get(Users, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

#-------------------------------- Logout Endpoint --------------------------------
# Delete session from redis and clear cookie
@app.post("/logout")
def logout(response: Response, session_id: str = Cookie(None)):
    if session_id:
        redis_client.delete(f"session:{session_id}")
        response.delete_cookie(key="session_id")
    return "Logged out successfully!"

#--------------------------------- Protected Endpoint Example --------------------------------
# Any route that requires authentication just add Depends(get_current_user)
@app.get("/protected")
def protected_route(current_user: Users = Depends(get_current_user)):
    return {"message": f"Hello {current_user.username}, you are authenticated!"}

    
if __name__ == "__main__":
    uvicorn.run(
        app,
        host="localhost",
        port=8000
    )

### Running the App
# Make sure PostgreSQL and Redis Containers are running
# Start the FastAPI server
# Then run python -m http.server 3000 (This is necessary to test CORS and cookie behavior from a frontend running on a different origin)
# Then access the html file from the localhost:3000
# Then test all the methods, keeping your network tab open in browser dev tools to see the cookies and requests being made.

