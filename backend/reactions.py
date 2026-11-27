import re
from fractions import Fraction
from math import gcd, lcm

from .formulas import SUBSCRIPTS, atom_counts

LIBRARY = [
    {"id": "water", "name": "Formation of water", "equation": "H2 + O2 → H2O", "type": "Combination",
     "explanation": "Hydrogen and oxygen combine to form water. Two molecules of hydrogen supply the four hydrogen atoms needed for two molecules of water."},
    {"id": "neutralization", "name": "Acid–base neutralization", "equation": "HCl + NaOH → NaCl + H2O", "type": "Acid–base neutralization",
     "explanation": "Hydrogen ions from the acid combine with hydroxide ions from the base to form water. Sodium and chloride ions remain in solution."},
    {"id": "iron", "name": "Oxidation of iron", "equation": "Fe + O2 → Fe2O3", "type": "Oxidation–reduction",
     "explanation": "Iron is oxidized and oxygen is reduced. Iron(III) oxide is the product in this simplified equation. Actual rust can contain several compounds."},
    {"id": "carbonate", "name": "Calcium carbonate decomposition", "equation": "CaCO3 → CaO + CO2", "type": "Decomposition",
     "explanation": "Calcium carbonate breaks down into calcium oxide and carbon dioxide. One formula unit supplies the atoms for both products."},
    {"id": "photosynthesis", "name": "Overall photosynthesis", "equation": "CO2 + H2O → C6H12O6 + O2", "type": "Overall biological process",
     "explanation": "This is the net equation for a series of light-powered reactions that store energy in sugars and release oxygen."},
]

ARROWS = re.compile(r"(?:→|⇒|⟶|->|=>|=)")
STATE = re.compile(r"\((?:aq|s|l|g)\)$")


def species(side):
    result = []
    for part in side.split("+"):
        part = re.sub(r"^[0-9]+\s*", "", part.strip())
        formula = STATE.sub("", part).strip().translate(SUBSCRIPTS).replace(".", "·")
        result.append((formula, atom_counts(formula)))
    if len({formula for formula, _ in result}) != len(result):
        raise ValueError("List each formula once on each side of the equation.")
    return result


def coefficients(matrix):
    # Reduce the conservation matrix with exact fractions to avoid rounding integer ratios.
    rows = [[Fraction(value) for value in row] for row in matrix]
    columns = len(rows[0])
    pivots = []
    for column in range(columns):
        row = len(pivots)
        candidate = next((index for index in range(row, len(rows)) if rows[index][column]), None)
        if candidate is None:
            continue
        rows[row], rows[candidate] = rows[candidate], rows[row]
        divisor = rows[row][column]
        rows[row] = [value / divisor for value in rows[row]]
        for index, other in enumerate(rows):
            factor = other[column]
            if index != row and factor:
                rows[index] = [current - factor * pivot for current, pivot in zip(other, rows[row])]
        pivots.append(column)

    free = [column for column in range(columns) if column not in pivots]
    if len(free) != 1:
        if free:
            raise ValueError("More than one independent balance is possible. Try an equation with fewer species.")
        raise ValueError("The formulas don't allow an atom-conserving balance. Check both sides.")
    solution = [Fraction(1)] * columns
    for row, column in enumerate(pivots):
        solution[column] = -rows[row][free[0]]
    if any(value <= 0 for value in solution):
        raise ValueError("Every listed substance needs a positive coefficient. Check the formulas and which side they are on.")

    scale = lcm(*(value.denominator for value in solution))
    integers = [int(value * scale) for value in solution]
    common = gcd(*integers)
    return [value // common for value in integers]


def balance(equation):
    sides = ARROWS.split(equation.strip())
    if len(sides) != 2 or not all(side.strip() for side in sides):
        raise ValueError("Enter reactants and products on either side of one arrow (→ or ->).")
    if equation.count("+") > 8:
        raise ValueError("Use at most ten substances in one equation.")
    if re.search(r"[⁺⁻^−]|[+-]\s*\+", equation):
        raise ValueError("Use neutral formulas. Ionic equations and charge balancing are outside this tool’s scope.")
    left, right = map(species, sides)
    reactants = {formula for formula, _ in left}
    products = {formula for formula, _ in right}
    if reactants & products:
        raise ValueError("Remove substances that appear on both sides before balancing.")
    left_elements = set().union(*(set(counts) for _, counts in left))
    right_elements = set().union(*(set(counts) for _, counts in right))
    if left_elements != right_elements:
        missing = ", ".join(sorted(left_elements ^ right_elements))
        raise ValueError(f"Every element must appear on both sides. Check {missing}.")
    ordered = sorted(left_elements)
    matrix = [[counts[element] for _, counts in left] + [-counts[element] for _, counts in right] for element in ordered]
    solution = coefficients(matrix)
    if any(value * max(counts.values()) > 2**50 for (_, counts), value in zip(left + right, solution)):
        raise ValueError("This equation would need very large atom counts. Try simpler formulas.")
    terms = [{"formula": formula, "coefficient": value} for (formula, _), value in zip(left + right, solution)]
    known = next((example for example in LIBRARY if [set(formula for formula, _ in species(side))
                  for side in ARROWS.split(example["equation"])] == [reactants, products]), None)
    return {"reactants": terms[:len(left)], "products": terms[len(left):],
            "type": known["type"] if known else "Custom equation",
            "explanation": known["explanation"] if known else "The coefficients conserve each element. Reaction details are available for equations in the library.",
            "elements": [{"symbol": element, "total": sum(counts[element] * value for (_, counts), value in zip(left, solution))}
                         for element in ordered]}
