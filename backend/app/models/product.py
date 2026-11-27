from sqlalchemy import Column, Integer, String, Float
from app.db.session import base
from sqlalchemy.orm import relationship

class Product(base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    price = Column(Float, nullable=False)
    quantity = Column(Integer, default=0, nullable=False)
    document = relationship(
        "ProductDocument",
        back_populates="product",
        uselist=False,
        cascade="all, delete-orphan",
    )