# Ingredient Query Annotation Guidelines V2

Date: 2026-12-03
Status: EXPLORATORY_DRAFT
Supervisor approval: PENDING
Independent annotation: NOT_COMPLETED

## 1. Objective

Evaluate recipe relevance separately from
ingredient-based cooking feasibility.

## 2. Evidence

Review each query-recipe pair using:

- Available pantry ingredients.
- Recipe title.
- Original ingredient text.
- Canonical ingredient names.
- Optional ingredient flags.
- Cooking instructions.

Do not use retrieval ranks or retrieval scores
to determine relevance.

## 3. Relevance labels

### RELEVANT

The recipe meaningfully uses the available
ingredients, especially ingredients that
contribute to the identity of the dish.

Missing ingredients do not automatically
make a recipe irrelevant.

Record the supporting ingredient evidence
and explain the relevance decision.

### NOT_RELEVANT

The recipe does not meaningfully satisfy
the ingredient-based search intent.

Incidental matches involving common
seasonings alone are insufficient.

A negative decision requires evidence.

### UNCERTAIN

Use when evidence is insufficient,
ingredient equivalence is ambiguous,
or ingredient roles cannot be established.

Do not force a positive or negative label.

## 4. Ingredient equivalence

Accept supported spelling variants,
singular/plural variants and preparation
variants where ingredient identity remains
unchanged.

Generic-to-specific relationships require
contextual review.

Do not assume that different ingredients,
processed products or substitutes are
automatically equivalent.

## 5. Feasibility

NAME_FEASIBLE:
All non-optional required ingredient names
are supported by the pantry.

NAME_NOT_FEASIBLE:
At least one required ingredient is missing.

UNVERIFIED:
Available evidence is insufficient.

Name feasibility does not establish
quantity feasibility or cooking success.

## 6. Coverage and pantry match

Coverage and pantry match are descriptive
metrics, not mandatory relevance thresholds.

Do not automatically assign relevance
using a fixed 50 percent threshold.

## 7. Annotation procedure

1. Read the pantry and original recipe.
2. Identify supported ingredient matches.
3. Identify ingredient roles in the dish.
4. Review missing and ambiguous ingredients.
5. Assign relevance and feasibility separately.
6. Record evidence and decision notes.

## 8. Evaluation safeguards

Preserve V1 labels and checksums.

Apply V2 criteria consistently to positive,
negative and uncertain candidates.

Do not tune criteria to improve Recall@5.

Do not treat uncertain or unjudged
candidates as confirmed negatives.

Record the number of queries with and
without positive judgments.

Freeze judgments before metric computation.

## 9. Limitations

The candidate pool is not exhaustive.

V2 was designed after initial exploratory
retrieval and annotation experiments.

AI-assisted labels are not independent
human annotations.

Dataset license verification is pending.

The resulting evaluation remains
exploratory until requirements are met
and supervisor approval is obtained.
