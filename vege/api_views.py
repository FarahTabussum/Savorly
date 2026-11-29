from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .themealdb import TheMealDBError, fetch_all_meals, fetch_meal, fetch_meals


@require_GET
def themealdb_recipes(request):
    """Return normalized TheMealDB recipes; optional `q` filters by meal name."""
    query = request.GET.get("q", "").strip()
    try:
        recipes = fetch_all_meals() if not query else fetch_meals(query)
    except TheMealDBError as exc:
        return JsonResponse(
            {
                "recipes": [],
                "count": 0,
                "source": "TheMealDB",
                "error": "TheMealDB is unavailable right now.",
                "detail": str(exc),
            },
            status=502,
        )

    return JsonResponse(
        {
            "recipes": recipes,
            "count": len(recipes),
            "source": "TheMealDB",
            "query": query or None,
        }
    )


@require_GET
def themealdb_recipe(request, meal_id):
    """Return one TheMealDB meal by `idMeal`."""
    try:
        meal = fetch_meal(meal_id)
    except TheMealDBError as exc:
        return JsonResponse(
            {
                "recipe": None,
                "source": "TheMealDB",
                "error": "TheMealDB is unavailable right now.",
                "detail": str(exc),
            },
            status=502,
        )

    if meal is None:
        return JsonResponse(
            {"recipe": None, "source": "TheMealDB", "error": "Recipe not found."},
            status=404,
        )

    return JsonResponse({"recipe": meal, "source": "TheMealDB"})
