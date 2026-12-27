
import json
from pathlib import Path

from .database import Base, engine, SessionLocal
from .models import Restaurant, Dish


# Dataset location
BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = (
    BASE_DIR
    / "dataset"
    / "1797832421911-twiggy_genie_v1"
    / "twiggy_genie_v1"
)


def load_json(filename):
    file_path = DATASET_DIR / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_database():
    # Create database tables
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # Load restaurants
        if db.query(Restaurant).count() == 0:
            restaurants = load_json("restaurants.json")

            for item in restaurants:
                db.add(Restaurant(**item))

            db.commit()
            print("Restaurants loaded successfully!")

        # Load dishes
        if db.query(Dish).count() == 0:
            dishes = load_json("dishes.json")

            for item in dishes:
                db.add(Dish(**item))

            db.commit()
            print("Dishes loaded successfully!")

        print("Database seeding completed!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
