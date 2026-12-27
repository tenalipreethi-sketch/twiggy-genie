
from pydantic import BaseModel, Field
from typing import Literal


class UserProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: float = Field(default=500, gt=0)


class TokenResponse(BaseModel):
    token: str


class CartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1)


class OrderConfirmation(BaseModel):
    confirmation_id: str


class MessageRequest(BaseModel):
    message: str
