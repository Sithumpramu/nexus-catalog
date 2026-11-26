from pydantic import BaseModel

# Base shared fields
class ProductBase(BaseModel):
    name: str
    price: float
    quantity: int = 0

# Schema for incoming POST/PUT requests
class ProductCreate(ProductBase):
    pass

# Schema returned back to React (includes the database-generated ID)
class ProductResponse(ProductBase):
    id: int

    class Config:
        from_attributes = True