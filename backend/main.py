
from datetime import datetime, timedelta
import secrets

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import inspect, text
from typing import Optional

from backend.database import Base, engine, get_db
from backend.models import User, Restaurant, Dish, CartItem, Order
from backend.schemas import UserProfile, TokenResponse, CartRequest, OrderConfirmation
from backend.auth import generate_token, get_current_user
from backend.seed import seed_database

app = FastAPI(
    title="Twiggy Genie API",
    description="Food ordering MCP commerce backend",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def normalize_allergen(value):
    value = str(value).strip().lower()
    aliases = {
        "peanut": "peanuts",
        "peanuts": "peanuts"
    }
    return aliases.get(value, value)



# DATABASE TABLES AND SAFE MIGRATION
Base.metadata.create_all(bind=engine)

columns = [
    column["name"]
    for column in inspect(engine).get_columns("orders")
]

with engine.begin() as connection:
    if "confirmation_expires_at" not in columns:
        connection.execute(text(
            "ALTER TABLE orders ADD COLUMN confirmation_expires_at DATETIME"
        ))

    if "items" not in columns:
        connection.execute(text(
            "ALTER TABLE orders ADD COLUMN items JSON"
        ))

@app.on_event("startup")
def startup_event():
    seed_database()
# HOME
@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running"
    }


# CREATE USER TOKEN
@app.post("/api/eval/token", response_model=TokenResponse)
def create_eval_token(
    profile: UserProfile,
    db: Session = Depends(get_db)
):
    token = generate_token()

    user = User(
        token=token,
        diet=profile.diet,
        allergens=profile.allergens,
        city=profile.city,
        budget=profile.budget
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {"token": token}


# SEARCH RESTAURANTS
@app.get("/api/restaurants")
def search_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    min_rating: Optional[float] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Restaurant).filter(
        Restaurant.is_open == True
    )

    if city:
        query = query.filter(
            Restaurant.city.ilike(f"%{city}%")
        )

    if cuisine:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if min_rating is not None:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    restaurants = query.all()

    return {
        "count": len(restaurants),
        "restaurants": [
            {
                "id": r.id,
                "name": r.name,
                "city": r.city,
                "cuisine": r.cuisine,
                "rating": r.rating,
                "is_open": r.is_open
            }
            for r in restaurants
        ]
    }


# GET RESTAURANT MENU
@app.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    db: Session = Depends(get_db)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(404, "Restaurant not found")

    dishes = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    ).all()

    return {
        "restaurant": restaurant.name,
        "restaurant_id": restaurant.id,
        "count": len(dishes),
        "menu": [
            {
                "id": d.id,
                "name": d.name,
                "veg_type": d.veg_type,
                "jain_friendly": d.jain_friendly,
                "spice_level": d.spice_level,
                "allergens": d.allergens,
                "price": d.price,
                "prep_minutes": d.prep_minutes,
                "rating": d.rating
            }
            for d in dishes
        ]
    }


# ADD ITEM TO CART
@app.post("/api/cart/add")
def add_to_cart(
    item: CartRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    dish = db.query(Dish).filter(
        Dish.id == item.dish_id
    ).first()

    if not dish:
        raise HTTPException(404, "Dish not found")

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(400, "Restaurant is closed")

    if user.diet == "veg" and dish.veg_type != "veg":
        raise HTTPException(400, "Only vegetarian dishes are allowed")

    if user.diet == "jain" and (
        dish.veg_type != "veg" or not dish.jain_friendly
    ):
        raise HTTPException(400, "This dish is not Jain friendly")

    if user.diet == "eggetarian" and dish.veg_type == "nonveg":
        raise HTTPException(400, "Non-vegetarian dishes are not allowed")

    user_allergens = {
        normalize_allergen(a) for a in (user.allergens or [])
    }

    dish_allergens = {
        normalize_allergen(a) for a in (dish.allergens or [])
    }

    if user_allergens.intersection(dish_allergens):
        raise HTTPException(
            400,
            "Dish contains an allergen from your profile"
        )

    cart_item = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.dish_id == item.dish_id
    ).first()

    if cart_item:
        cart_item.quantity += item.quantity
    else:
        cart_item = CartItem(
            user_id=user.id,
            dish_id=item.dish_id,
            quantity=item.quantity
        )
        db.add(cart_item)

    db.commit()
    db.refresh(cart_item)

    return {
        "message": "Item added to cart",
        "dish": dish.name,
        "quantity": cart_item.quantity
    }


# VIEW CART
@app.get("/api/cart")
def view_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    items = db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).all()

    cart = []
    total = 0

    for item in items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if dish:
            subtotal = dish.price * item.quantity
            total += subtotal

            cart.append({
                "dish_id": dish.id,
                "name": dish.name,
                "price": dish.price,
                "quantity": item.quantity,
                "subtotal": subtotal
            })

    return {
        "user_id": user.id,
        "count": len(cart),
        "items": cart,
        "total": round(total, 2)
    }


# REMOVE ONE DISH FROM CART
@app.delete("/api/cart/items/{dish_id}")
def remove_cart_item(
    dish_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    item = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.dish_id == dish_id
    ).first()

    if not item:
        raise HTTPException(404, "Cart item not found")

    db.delete(item)
    db.commit()

    return {
        "message": "Item removed from cart",
        "dish_id": dish_id
    }


# CLEAR CART
@app.delete("/api/cart")
def clear_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).delete()

    db.commit()

    return {"message": "Cart cleared successfully"}


# ORDER PREVIEW
@app.post("/api/orders/preview")
def preview_order(
    confirm_high_value: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    cart_items = db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).all()

    if not cart_items:
        raise HTTPException(400, "Your cart is empty")

    order_items = []
    total = 0

    for item in cart_items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if not dish:
            raise HTTPException(400, "A dish in your cart no longer exists")

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise HTTPException(
                400,
                f"{dish.name}: restaurant is closed"
            )

        user_allergens = {
            normalize_allergen(a) for a in (user.allergens or [])
        }
        dish_allergens = {
            normalize_allergen(a) for a in (dish.allergens or [])
        }

        if user_allergens.intersection(dish_allergens):
            raise HTTPException(
                400,
                f"{dish.name} contains an allergen from your profile"
            )

        subtotal = dish.price * item.quantity
        total += subtotal

        order_items.append({
            "dish_id": dish.id,
            "name": dish.name,
            "quantity": item.quantity,
            "price": dish.price,
            "subtotal": round(subtotal, 2)
        })

    total = round(total, 2)

    if total > 2000 and not confirm_high_value:
        return {
            "message": "Extra confirmation required for orders above Rs. 2000",
            "items": order_items,
            "total": total,
            "requires_extra_confirmation": True,
            "confirmation_id": None
        }

    confirmation_id = secrets.token_urlsafe(24)
    expiry = datetime.utcnow() + timedelta(minutes=10)

    order = Order(
        user_id=user.id,
        total=total,
        status="PENDING_CONFIRMATION",
        confirmation_id=confirmation_id,
        confirmation_expires_at=expiry,
        items=order_items
    )

    db.add(order)
    db.commit()
    db.refresh(order)

    return {
        "message": "Order preview created",
        "order_id": order.id,
        "items": order_items,
        "total": total,
        "status": order.status,
        "confirmation_id": confirmation_id,
        "expires_at": expiry.isoformat(),
        "requires_extra_confirmation": False
    }


# PLACE ORDER
@app.post("/api/orders/place")
def place_order(
    confirmation: OrderConfirmation,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.confirmation_id == confirmation.confirmation_id,
        Order.user_id == user.id
    ).first()

    if not order:
        raise HTTPException(404, "Invalid confirmation ID")

    if order.status != "PENDING_CONFIRMATION":
        raise HTTPException(400, "This confirmation ID has already been used")

    if not order.confirmation_expires_at:
        raise HTTPException(400, "Confirmation expiry is missing")

    if datetime.utcnow() > order.confirmation_expires_at:
        raise HTTPException(400, "Confirmation ID has expired")

    cart_items = db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).all()

    current_total = 0

    for item in cart_items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if dish:
            current_total += dish.price * item.quantity

    if round(current_total, 2) != round(order.total, 2):
        raise HTTPException(
            400,
            "Cart changed after preview. Please preview the order again."
        )

    order.status = "PLACED"
    order.confirmation_expires_at = None

    db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).delete()

    db.commit()
    db.refresh(order)

    return {
        "message": "Order placed successfully",
        "order_id": order.id,
        "total": order.total,
        "status": order.status
    }


# TRACK ORDER
@app.get("/api/orders/{order_id}")
def track_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user.id
    ).first()

    if not order:
        raise HTTPException(404, "Order not found")

    return {
        "order_id": order.id,
        "items": order.items or [],
        "total": order.total,
        "status": order.status
    }


# SIMULATE ORDER STATUS PROGRESSION
@app.post("/api/orders/{order_id}/advance")
def advance_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user.id
    ).first()

    if not order:
        raise HTTPException(404, "Order not found")

    stages = [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED"
    ]

    if order.status not in stages:
        raise HTTPException(
            400,
            "This order cannot be advanced"
        )

    current_index = stages.index(order.status)

    if current_index < len(stages) - 1:
        order.status = stages[current_index + 1]
        db.commit()

    return {
        "order_id": order.id,
        "status": order.status,
        "message": "Order status updated"
    }


# CANCEL ORDER
@app.post("/api/orders/{order_id}/cancel")
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user.id
    ).first()

    if not order:
        raise HTTPException(404, "Order not found")

    if order.status not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(
            400,
            "Order can no longer be cancelled"
        )

    order.status = "CANCELLED"
    db.commit()

    return {
        "message": "Order cancelled successfully",
        "order_id": order.id,
        "status": order.status
    }
