from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

# Schema returned to the client (excludes password entirely)
class UserResponse(BaseModel):
    id: int
    email: EmailStr

    class Config:
        from_attributes = True

# Schema for the JWT token returned on login
class Token(BaseModel):
    access_token: str
    token_type: str
    email: EmailStr 

class TokenData(BaseModel):
    email: EmailStr | None = None

class GoogleAuthPayload(BaseModel):
    credential: str
    