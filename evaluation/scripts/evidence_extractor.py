import re

from matching_retrieval import (
    normalize_pantry,
    get_required_ingredients,
    calculate_coverage,
)


def extract_ingredient_evidence(recipe, ingredients):
    pantry = normalize_pantry(ingredients)
    required = get_required_ingredients(recipe)

    matched = sorted(pantry & required)
    missing = sorted(required - pantry)

    return {
        "recipe_id": str(recipe["source_row_id"]),
        "title": recipe["title"],
        "coverage": calculate_coverage(pantry, required),
        "matched_ingredients": matched,
        "missing_ingredients": missing,
        "name_feasible": bool(required) and not missing,
    }


def extract_nutrition_evidence(recipe):
    texts = (
        recipe.get("ingredients", [])
        + recipe.get("directions", [])
    )

    pattern = re.compile(
        r"\b\d+(?:\.\d+)?\s*(?:calories?|kcal)\b",
        re.IGNORECASE,
    )

    return [
        text for text in texts
        if pattern.search(text)
    ]


def extract_substitution_evidence(
    recipe, ingredient_a, ingredient_b
):
    texts = (
        recipe.get("ingredients", [])
        + recipe.get("directions", [])
    )

    a = re.escape(ingredient_a.strip())
    b = re.escape(ingredient_b.strip())

    if not a or not b:
        return []

    connector = r"\s+(?:or|instead of|in place of)\s+"

    pattern = re.compile(
        rf"\b(?:{a}{connector}{b}|{b}{connector}{a})\b",
        re.IGNORECASE,
    )

    return [
        text for text in texts
        if pattern.search(text)
    ]


def extract_cooking_evidence(recipe):
    return [
        step.strip()
        for step in recipe.get("directions", [])
        if isinstance(step, str) and step.strip()
    ]
