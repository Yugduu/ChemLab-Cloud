import json
import re
from collections import Counter
from pathlib import Path

ATOMIC_WEIGHTS = json.loads(Path(__file__).with_name("data").joinpath("atomic_weights.json").read_text(encoding="utf-8"))
SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
TOKEN = re.compile(r"[A-Z][a-z]?|[0-9]+|[()\[\]]")
GROUPS = {"(": ")", "[": "]"}


def atom_counts(formula: str) -> Counter:
    """Parse element symbols, nested groups, and hydrate multipliers."""
    formula = formula.strip().translate(SUBSCRIPTS).replace("·", ".")
    if not formula or len(formula) > 120:
        raise ValueError("Enter a chemical formula of 1 to 120 characters.")

    def multiplier(value):
        if value.startswith("0") or len(value) > 4:
            raise ValueError("Atom counts and multipliers must be whole numbers from 1 to 9999.")
        return int(value)

    total = Counter()
    for index, part in enumerate(formula.split(".")):
        tokens = TOKEN.findall(part)
        if not tokens or "".join(tokens) != part:
            raise ValueError("Use element symbols, subscripts, parentheses or brackets, and hydrate dots (·).")

        factor = multiplier(tokens.pop(0)) if index and tokens[0].isdigit() else 1
        if not tokens:
            raise ValueError("Each part of a formula must contain an element.")
        stack = [(None, Counter())]
        cursor = 0
        while cursor < len(tokens):
            token = tokens[cursor]
            cursor += 1
            if token in GROUPS:
                stack.append((GROUPS[token], Counter()))
                continue
            if token in GROUPS.values():
                expected, counts = stack[-1]
                if token != expected or not counts:
                    raise ValueError("Check for mismatched or empty groups in the formula.")
                stack.pop()
            elif token in ATOMIC_WEIGHTS:
                counts = Counter({token: 1})
            elif token.isdigit():
                raise ValueError("Place subscripts after an element or a closed group.")
            else:
                raise ValueError(f"Unknown element symbol '{token}'. Element symbols are case-sensitive.")

            count = 1
            if cursor < len(tokens) and tokens[cursor].isdigit():
                count = multiplier(tokens[cursor])
                cursor += 1
            stack[-1][1].update({name: amount * count for name, amount in counts.items()})
        if len(stack) != 1:
            raise ValueError("Close every parenthesis or bracket in the formula.")
        total.update({name: amount * factor for name, amount in stack[0][1].items()})
    if total.total() > 1_000_000:
        raise ValueError("This formula contains too many atoms to process.")
    return total
