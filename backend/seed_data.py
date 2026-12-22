"""Load the original competition JSON files into SQL Server; IDs are preserved."""
import json
from pathlib import Path
from sqlalchemy import select
from app.database import Base, engine, SessionLocal
from app.models import Restaurant, Dish

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

def main():
    Base.metadata.create_all(bind=engine)
    restaurants = json.loads((DATA / "restaurants.json").read_text(encoding="utf-8"))
    dishes = json.loads((DATA / "dishes.json").read_text(encoding="utf-8"))
    db = SessionLocal()
    try:
        for r in restaurants:
            if not db.get(Restaurant, r["id"]):
                db.add(Restaurant(**r))
        db.commit()
        for d in dishes:
            if not db.get(Dish, d["id"]):
                row = dict(d)
                row["allergens_json"] = json.dumps(row.pop("allergens", []))
                db.add(Dish(**row))
        db.commit()
        print(f"Seed complete: {len(restaurants)} restaurants, {len(dishes)} dishes.")
    finally:
        db.close()

if __name__ == "__main__":
    main()
