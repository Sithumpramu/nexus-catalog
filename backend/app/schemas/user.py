from typing import Literal
from pydantic import BaseModel, EmailStr

UserRole = Literal["admin", "customer"]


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
    role: UserRole

    class Config:
        from_attributes = True


# Schema for the JWT token returned on login
class Token(BaseModel):
    access_token: str
    token_type: str
    email: EmailStr
    role: UserRole


class TokenData(BaseModel):
    email: EmailStr | None = None
    role: UserRole | None = None


class GoogleAuthPayload(BaseModel):
    credential: str

class UserRoleUpdate(BaseModel):
    role: UserRole