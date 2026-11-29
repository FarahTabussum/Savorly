"""Small TheMealDB API client.

TheMealDB is read-only here. Recipes added by approved Savorly chefs remain in
Savorly's own `recipe` model; TheMealDB recipes are normalized for display/API
use and are not editable through Savorly.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

THEMEALDB_API_KEY = os.environ.get("THEMEALDB_API_KEY", "1")
THEMEALDB_BASE_URL = os.environ.get(
    "THEMEALDB_BASE_URL",
    "https://www.themealdb.com/api/json/v1",
).rstrip("/")
THEMEALDB_TIMEOUT_SECONDS = float(os.environ.get("THEMEALDB_TIMEOUT_SECONDS", "8"))


class TheMealDBError(Exception):
    """Raised when TheMealDB cannot be reached or returns invalid data."""


def _clean(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _api_url(endpoint: str, params: dict[str, str] | None = None) -> str:
    base = f"{THEMEALDB_BASE_URL}/{THEMEALDB_API_KEY}/{endpoint.lstrip('/')}"
    if params:
        return f"{base}?{urlencode(params)}"
    return base


def _fetch_json(endpoint: str, params: dict[str, str] | None = None) -> dict[str, Any]:
    request = Request(
        _api_url(endpoint, params),
        headers={
            "Accept": "application/json",
            "User-Agent": "Savorly TheMealDB integration",
        },
    )
    try:
        with urlopen(request, timeout=THEMEALDB_TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
        raise TheMealDBError(str(exc)) from exc

    if not isinstance(payload, dict):
        raise TheMealDBError("Unexpected TheMealDB response")
    return payload


def ingredients(meal: dict[str, Any]) -> list[dict[str, str]]:
    """Extract TheMealDB's strIngredientN/strMeasureN fields."""
    items: list[dict[str, str]] = []
    for index in range(1, 21):
        name = _clean(meal.get(f"strIngredient{index}"))
        measure = _clean(meal.get(f"strMeasure{index}"))
        if name:
            items.append({"name": name, "measure": measure})
    return items


def normalize_meal(meal: dict[str, Any]) -> dict[str, Any]:
    meal_id = _clean(meal.get("idMeal"))
    name = _clean(meal.get("strMeal")) or "Untitled recipe"
    instructions = _clean(meal.get("strInstructions"))
    category = _clean(meal.get("strCategory"))
    area = _clean(meal.get("strArea"))
    country = _clean(meal.get("strCountry"))
    image_url = _clean(meal.get("strMealThumb"))
    source_url = _clean(meal.get("strSource"))
    youtube_url = _clean(meal.get("strYoutube"))
    tags = [tag.strip() for tag in _clean(meal.get("strTags")).split(",") if tag.strip()]
    ingredient_list = ingredients(meal)

    ingredient_lines = [
        f"{item['measure']} {item['name']}".strip()
        for item in ingredient_list
    ]
    description_parts = [
        f"Category: {category}" if category else "",
        f"Area: {area}" if area else "",
        f"Country: {country}" if country else "",
        "Ingredients:\n" + "\n".join(ingredient_lines) if ingredient_lines else "",
        f"Instructions:\n{instructions}" if instructions else "",
    ]
    recipe_description = "\n\n".join(part for part in description_parts if part) or name

    return {
        "id": f"themealdb-{meal_id}" if meal_id else None,
        "source": "TheMealDB",
        "source_id": meal_id or None,
        "name": name,
        "recipe_name": name,
        "recipe_description": recipe_description,
        "recipe_image": image_url or None,
        "image_url": image_url or None,
        "posted_by": "TheMealDB",
        "author": "TheMealDB",
        "category": category or None,
        "area": area or None,
        "country": country or None,
        "instructions": instructions or None,
        "ingredients": ingredient_list,
        "tags": tags,
        "youtube_url": youtube_url or None,
        "source_url": source_url or None,
        "can_edit": False,
        "can_manage": False,
    }


def fetch_meals(query: str = "") -> list[dict[str, Any]]:
    """Fetch TheMealDB meals. Blank query asks TheMealDB for all meals."""
    payload = _fetch_json("search.php", {"s": query})
    meals = payload.get("meals") or []
    if not isinstance(meals, list):
        raise TheMealDBError("Unexpected TheMealDB meals payload")
    return [normalize_meal(meal) for meal in meals if isinstance(meal, dict)]


@lru_cache(maxsize=1)
def fetch_all_meals() -> list[dict[str, Any]]:
    """Fetch TheMealDB meals across blank search and first-letter searches."""
    meals_by_id: dict[str, dict[str, Any]] = {}

    def add_payload(payload: dict[str, Any]) -> None:
        meals = payload.get("meals") or []
        if not isinstance(meals, list):
            return
        for meal in meals:
            if not isinstance(meal, dict):
                continue
            meal_id = _clean(meal.get("idMeal"))
            if meal_id:
                meals_by_id[meal_id] = normalize_meal(meal)

    add_payload(_fetch_json("search.php", {"s": ""}))
    for prefix in "abcdefghijklmnopqrstuvwxyz0123456789":
        add_payload(_fetch_json("search.php", {"f": prefix}))

    return list(meals_by_id.values())


def fetch_meal(meal_id: str) -> dict[str, Any] | None:
    payload = _fetch_json("lookup.php", {"i": meal_id})
    meals = payload.get("meals") or []
    if not meals:
        return None
    if not isinstance(meals, list) or not isinstance(meals[0], dict):
        raise TheMealDBError("Unexpected TheMealDB meal payload")
    return normalize_meal(meals[0])
