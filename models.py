from sqlalchemy import Column , Integer, String,ForeignKey,Boolean,DateTime,func
from sqlalchemy.orm import relationship

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
Base=declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    role = Column(String, nullable=False)
    created_by = Column(String, nullable=True)
    salt = Column(String, nullable=False)
    hash_password = Column(String, nullable=False)
    jobs = relationship("Job", back_populates="user")
    assignments = relationship("JunctionTable", back_populates="user")

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    assignments = relationship("JunctionTable", back_populates="job")

    user = relationship("User", back_populates="jobs")

class JunctionTable(Base):
    __tablename__ = "junction_table"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)

    user = relationship("User", back_populates="assignments")
    job = relationship("Job", back_populates="assignments")