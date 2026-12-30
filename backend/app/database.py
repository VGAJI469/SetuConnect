import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Base

url = os.getenv("DATABASE_URL", "sqlite:///./setuconnect.db")
engine = create_engine(url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {})
Session = sessionmaker(bind=engine, expire_on_commit=False)


def initialize():
    Base.metadata.create_all(engine)
