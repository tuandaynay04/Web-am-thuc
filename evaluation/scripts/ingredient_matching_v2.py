import re
import unicodedata


ALIASES = {
    "eggs": "egg",
    "bananas": "banana",
    "apples": "apple",
    "onions": "onion",
    "potatoes": "potato",
    "tomatoes": "tomato",
    "carrots": "carrot",
    "green peppers": "green pepper",
    "green onions": "green onion",
    "carrot chunks": "carrot",
    "well beaten egg": "egg",
    "well-beaten egg": "egg",
    "egg, well beaten": "egg",
    "stick butter": "butter",
}


def normalize_name_v2(value):
    if not isinstance(value, str):
        return ""

    value = unicodedata.normalize("NFKC", value)
    value = value.casefold().strip()
    value = re.sub(r"\s+", " ", value)

    return ALIASES.get(value, value)


def normalize_pantry_v2(ingredients):
    return {
        normalize_name_v2(name)
        for name in ingredients
        if isinstance(name, str) and name.strip()
    }


def match_ingredients_v2(pantry, required):
    pantry_names = normalize_pantry_v2(pantry)

    required_names = {
        name.strip()
        for name in required
        if isinstance(name, str) and name.strip()
    }

    matched = sorted(
        name for name in required_names
        if normalize_name_v2(name) in pantry_names
    )

    missing = sorted(required_names - set(matched))

    coverage = (
        len(matched) / len(required_names)
        if required_names else 0.0
    )

    return {
        "matched_ingredients": matched,
        "missing_ingredients": missing,
        "matched_count": len(matched),
        "required_count": len(required_names),
        "coverage": coverage,
        "name_feasible": bool(required_names) and not missing,
        "quantity_verified": False,
    }
