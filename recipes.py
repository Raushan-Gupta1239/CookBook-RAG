"""Turn a cookbook export into one complete record per recipe."""
import csv
import json
from pathlib import Path


def load_recipes(path):
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as f:
        if path.suffix.lower() == ".csv":
            rows = list(csv.DictReader(f))
        elif path.suffix.lower() == ".json":
            rows = json.load(f)
        else:
            raise ValueError("Use .csv or .json (one row or object per recipe).")
    if not isinstance(rows, list) or not rows:
        raise ValueError("The cookbook must contain at least one recipe.")
    recipes = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"Recipe {i} must be an object.")
        recipe = {"id": i, "source": f"{path.name}, recipe {i}"}
        for key in ("title", "ingredients", "steps", "minutes"):
            value = row.get(key)
            if isinstance(value, list):
                value = ("; " if key == "ingredients" else "\n").join(
                    str(part).strip() for part in value if str(part).strip()
                )
            recipe[key] = str(value).strip() if value is not None else ""
        if not all(recipe[key] for key in ("title", "ingredients", "steps")):
            raise ValueError(f"Recipe {i} needs title, ingredients, and steps.")
        if row.get("source"):
            recipe["source"] = str(row["source"]).strip()
        if row.get("source_url"):
            recipe["source_url"] = str(row["source_url"]).strip()
        recipes.append(recipe)
    return recipes
