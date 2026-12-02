import re
import unicodedata


# Controlled vocabulary for shared ingredient heads.
SHARED_SUFFIX_MODIFIERS = {
    "flour": {
        "all-purpose", "bread", "cake",
        "rye", "wheat", "rice", "corn",
        "whole wheat", "self-rising",
    },
    "cheese": {
        "swiss", "cheddar", "gouda",
        "edam", "mozzarella", "parmesan",
        "feta", "cream", "ricotta",
    },
    "cake mix": {
        "chocolate", "white", "yellow",
        "vanilla", "lemon", "spice",
    },
    "pudding mix": {
        "vanilla", "chocolate",
        "butterscotch", "lemon",
    },
    "milk": {
        "whole", "skim", "soy",
        "almond", "oat", "coconut",
    },
    "beans": {
        "navy", "pinto", "kidney",
        "black", "white",
    },
    "oil": {
        "olive", "sunflower", "canola",
        "vegetable", "sesame", "peanut",
    },
    "sugar": {
        "white", "brown", "powdered",
        "granulated", "confectioners",
    },
    "yeast": {
        "dry", "fresh", "instant",
        "active dry",
    },
}

NEGATION_PATTERN = re.compile(
    r"\b(?:do not|don't|never|must not|"
    r"cannot|can't|not recommended|"
    r"not suitable|avoid|except)\b",
    re.IGNORECASE,
)


UNITS = (
    r"cups?|c\.?|"
    r"tablespoons?|tbsp\.?|"
    r"teaspoons?|tsp\.?|"
    r"ounces?|oz\.?|"
    r"pounds?|lbs?\.?|"
    r"packages?|pkg\.?|"
    r"cans?|boxes?|"
    r"sticks?|slices?|"
    r"stems?|cakes?|"
    r"bunches|bunch"
)

NUMBER = r"\d+(?:[./]\d+)?"


def normalize_text(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.casefold()
    text = text.replace("⁄", "/")
    return re.sub(r"\s+", " ", text).strip()


def normalize_name(text):
    text = normalize_text(text)

    text = re.sub(
        r"\([^)]*\)",
        " ",
        text,
    )

    text = re.sub(
        rf"^(?:{NUMBER}\s+)*{NUMBER}"
        rf"(?:\s*(?:to|[-–])\s*"
        rf"(?:{NUMBER}\s+)*{NUMBER})?"
        rf"\s*",
        "",
        text,
    ).strip()

    text = re.sub(
        rf"^(?:{UNITS})(?=\s|$)",
        "",
        text,
    ).strip()

    text = re.sub(
        r"^(?:(?:freshly|unsifted|"
        r"sifted|shredded|melted|"
        r"chopped|medium|whole|large|"
        r"small)\s+)+",
        "",
        text,
    )

    text = text.split(",")[0]

    return text.strip(" .;:-")


def resolve_shared_suffix(left, right):
    for suffix, modifiers in SHARED_SUFFIX_MODIFIERS.items():

        if not right.endswith(" " + suffix):
            continue

        right_modifier = right[
            :-(len(suffix) + 1)
        ].strip()

        if (
            left in modifiers
            and right_modifier in modifiers
        ):
            return left + " " + suffix

    return left


def parse_alternatives(text):
    normalized = normalize_text(text)

    # Reject ambiguous or negated alternatives
    # before removing parenthetical information.
    if NEGATION_PATTERN.search(normalized):
        return []

    if not re.search(r"\bor\b", normalized):
        return []

    # Avoid treating quantity ranges as alternatives.
    if re.search(
        r"\b\d+\s+or\s+\d+\s+(?:minutes?|hours?)\b",
        normalized,
    ):
        return []

    parts = re.split(
        r"\s+\bor\b\s+",
        normalized,
    )

    if len(parts) != 2:
        return []

    left = normalize_name(parts[0])
    right = normalize_name(parts[1])

    if not left or not right:
        return []

    if left == right:
        return []

    if not re.search(r"[a-z]", left):
        return []

    if not re.search(r"[a-z]", right):
        return []

    alternatives = [left, right]

    expanded = resolve_shared_suffix(left, right)

    if expanded != left:
        alternatives.append(expanded)

    return list(dict.fromkeys(alternatives))


def matches_name(candidate, requested):
    candidate = normalize_name(candidate)
    requested = normalize_name(requested)

    if not candidate or not requested:
        return False

    return candidate == requested


def extract_substitution_evidence_v3(
    recipe,
    ingredient_a,
    ingredient_b=None,
):
    if not ingredient_a:
        return []

    evidence = []

    # Restrict parsing to ingredient lines.
    for text in recipe.get("ingredients", []):

        if not isinstance(text, str):
            continue

        alternatives = parse_alternatives(text)

        if len(alternatives) < 2:
            continue

        matched_a = [
            name for name in alternatives
            if matches_name(name, ingredient_a)
        ]

        if not matched_a:
            continue

        if ingredient_b is not None:

            matched_b = [
                name for name in alternatives
                if matches_name(name, ingredient_b)
            ]

            if not matched_b:
                continue

            if set(matched_a) & set(matched_b):
                continue

        if text not in evidence:
            evidence.append(text)

    return evidence
