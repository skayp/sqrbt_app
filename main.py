from typing import Optional
from fastapi import FastAPI,Security,HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from pydantic import BaseModel
from typing import Optional
from security import get_password_hash, verify_password, generate_salt
from schemas import  TokenBase, TokenUser, UserTokenData
from jwt_meth import create_token_for_user,validate_token,get_user_from_token

from sqlalchemy.ext.declarative import declarative_base
from models import Base
from sqlalchemy import Column , Integer, String,ForeignKey,Boolean,DateTime,func,select
from sqlalchemy.orm import relationship

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from models import User,Job,JunctionTable
DATABASE_URL = "postgresql+asyncpg://postgres:54321@localhost/test"

engine=create_async_engine(DATABASE_URL,future=True,echo=True)
session=sessionmaker(engine,class_=AsyncSession,expire_on_commit=False)
async def get_db_async():
    print("Opening DB connection...")
    async with session() as db:
        yield db
    print("DB connection closed.")

from fastapi import Depends

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


#Schemas 
class CreateRequest(BaseModel):
    name: str
    age: int
    section: Optional[str] = None

class CreateUserRequest(BaseModel):
    name: str
    email: str
    password: str
    role: str

class LoginRequest(BaseModel):
    email: str
    password: str
class CreateJobRequest(BaseModel):
    title: str
    description: Optional[str] = None

security_scheme = HTTPBearer()
def verify_token_and_get_data(credentials: HTTPAuthorizationCredentials = Security(security_scheme)):
    token = credentials.credentials
    try:
        if not validate_token(token):
            raise HTTPException(status_code=401, detail="Invalid token")
        else:
            payload = get_user_from_token(token)
            return payload

    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid token")



app = FastAPI()
@app.on_event("startup")
async def on_startup():
    await init_db()


@app.get("/")
async def root():
    return("Hello")

@app.post("/create")
async def create_user(request: CreateUserRequest, db: AsyncSession = Depends(get_db_async)):
    try:
        user = await db.get(User, request.email)

        if user:
            return {"message": "User already exists"}
        salt = generate_salt()
        hashed_password = get_password_hash(salt + request.password)
        new_user = User(id=request.email, name=request.name, email=request.email, role=request.role, salt=salt, hash_password=hashed_password)
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
        return {"message": f"User created with email: {request.email} and role: {request.role} "}
    except Exception as e:
        return {"message": "Error creating user", "error": str(e)}

@app.post("/login")
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db_async)):
    try:
        user = await db.get(User, request.email)
        if not user:
            return {"message": "Invalid email or password"}
        if not verify_password(user.salt + request.password, user.hash_password):
            return {"message": "Invalid email or password"}
        
        token_data = TokenUser(id=user.id, uname=user.name, role=user.role)
        tokens = create_token_for_user(token_data)
        return {"message": f"Login successful for user: {user.name} with role: {user.role}","tokens": tokens}
    except Exception as e:
        return {"message": "Error logging in", "error": str(e)}

@app.post("/post_job")
async def post_job(request: CreateJobRequest, db: AsyncSession = Depends(get_db_async), user: TokenUser = Depends(verify_token_and_get_data)):
    try:
        if user.role!="admin":
            return {"message": "Only users with role 'admin' can post jobs"}
        new_job = Job(title=request.title, description=request.description, user_id=user.id)
        db.add(new_job)
        await db.commit()
        await db.refresh(new_job)
        return {"message": "Job posted successfully", "job": new_job}
    except Exception as e:
        return {"message": "Error posting job", "error": str(e)}

@app.post("/get_all_jobs")
async def get_all_jobs(db: AsyncSession = Depends(get_db_async), user: TokenUser = Depends(verify_token_and_get_data)):
    try:
        result = await db.execute(
            select(Job)
        )
        jobs = result.scalars().all()
        return {"jobs": jobs}
    except Exception as e:
        return {"message": "Error fetching jobs", "error": str(e)}

@app.post("/apply_job/{job_id}")
async def apply_job(job_id: int, db: AsyncSession = Depends(get_db_async), user: TokenUser = Depends(verify_token_and_get_data)):
    try:
        role=user.role
        if role!="user":
            return {"message": "Only users with role 'user' can apply for jobs"}
        job = await db.get(Job, job_id)
        if not job:
            return {"message": "Job not found"}
        
        new_application = JunctionTable(user_id=user.id, job_id=job.id)
        db.add(new_application)
        await db.commit()
        await db.refresh(new_application)
        return {"message": f"Applied for job: {job.title}"}
    except Exception as e:
        return {"message": "Error applying for job", "error": str(e)}

@app.post("/get_my_applied_jobs")
async def get_my_applied_jobs(db: AsyncSession = Depends(get_db_async), user: TokenUser = Depends(verify_token_and_get_data)):
    try:
        if user.role!="user":
            return {"message": "Only users with role 'user' can view their applied jobs"}
        result = await db.execute(
            select(Job).join(JunctionTable).where(JunctionTable.user_id == user.id)
        )
        jobs = result.scalars().all()
        return {"applied_jobs": jobs}
    except Exception as e:
        return {"message": "Error fetching applied jobs", "error": str(e)}


@app.post("/get_candidates/{job_id}")
async def get_candidates(job_id: int, db: AsyncSession = Depends(get_db_async), user: TokenUser = Depends(verify_token_and_get_data)):
    try:
        if user.role!="admin":
            return {"message": "Only users with role 'admin' can view candidates"}
        result = await db.execute(
            select(User).join(JunctionTable).where(JunctionTable.job_id == job_id)
        )
        candidates = result.scalars().all()
        cand=[]
        for user in candidates:
            cand.append({"id": user.id, "name": user.name, "email": user.email})
        return {"candidates": cand}
    except Exception as e:
        return {"message": "Error fetching candidates", "error": str(e)}
