from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL)
Session = sessionmaker(autocommit = False, autoflush=False, bind=engine)

base = declarative_base()

def get_db():
    db = Session()
    try:
        yield db
    finally:
        db.close()
