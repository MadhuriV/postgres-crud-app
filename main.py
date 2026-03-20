from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker, Session
import os

# Default local postgres connection string, but can be customized using an environment variable
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://madhurivelaga@localhost:5432/postgres")

# Setup SQLAlchemy engine and session
try:
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base = declarative_base()
except Exception as e:
    print(f"Error configuring database engine: {e}")
    raise

# Define the User Database Model matching the user's specification
class User(Base):
    __tablename__ = "users"

    name = Column(String(255))
    email = Column(String(255), primary_key=True, index=True)
    age = Column(Integer)

# Create the table in the connected database if it doesn't already exist
try:
    Base.metadata.create_all(bind=engine)
except Exception as e:
    print("Could not create database tables. Ensure PostgreSQL is running and credentials are correct.")
    print("Error:", e)

# Initialize FastAPI app
app = FastAPI(title="Users CRUD API")

# Pydantic Schemas for Request/Response validation
class UserCreate(BaseModel):
    name: str
    email: str
    age: int

class UserUpdate(BaseModel):
    name: str | None = None
    age: int | None = None

class UserResponse(BaseModel):
    name: str
    email: str
    age: int

    model_config = {"from_attributes": True}

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- CRUD Endpoints ---

@app.post("/users/", response_model=UserResponse, status_code=201)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="User with this email already exists")
    
    new_user = User(name=user.name, email=user.email, age=user.age)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.get("/users/", response_model=list[UserResponse])
def read_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    users = db.query(User).offset(skip).limit(limit).all()
    return users

@app.get("/users/{email}", response_model=UserResponse)
def read_user(email: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@app.put("/users/{email}", response_model=UserResponse)
def update_user(email: str, user_update: UserUpdate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == email).first()
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user_update.name is not None:
        db_user.name = user_update.name
    if user_update.age is not None:
        db_user.age = user_update.age
        
    db.commit()
    db.refresh(db_user)
    return db_user

@app.delete("/users/{email}")
def delete_user(email: str, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == email).first()
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    
    db.delete(db_user)
    db.commit()
    return {"detail": "User deleted successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
