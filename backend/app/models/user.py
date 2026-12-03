from sqlalchemy import Column, Integer, String
from app.db.session import base 
class User(base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=True)
    google_id = Column(String, unique=True, nullable=True)
    role = Column(String(20), nullable=False, default="customer", server_default="customer")