from math import isfinite

from .formulas import ATOMIC_WEIGHTS, atom_counts


def number(values, name, label):
    value = values.get(name)
    try:
        quantity = float(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f"Enter a number for {label}.") from None
    if isinstance(value, bool) or not isfinite(quantity) or not 1e-12 <= quantity <= 1e12:
        raise ValueError(f"Enter a positive number from 1e-12 to 1e12 for {label}.")
    return quantity


def show(value):
    return f"{value:.7g}"


def formula_result(values, composition):
    formula = values.get("formula")
    if not isinstance(formula, str):
        raise ValueError("Enter a chemical formula, for example Ca(OH)2.")
    counts = atom_counts(formula)
    for symbol in counts:
        if ATOMIC_WEIGHTS[symbol] is None:
            raise ValueError(f"{symbol} has no standard atomic weight. This calculator uses standard weights for natural isotope mixtures.")
    rows = [{"element": symbol, "count": count, "weight": ATOMIC_WEIGHTS[symbol],
             "contribution": ATOMIC_WEIGHTS[symbol] * count} for symbol, count in counts.items()]
    mass = sum(row["contribution"] for row in rows)
    for row in rows:
        row["percent"] = 100 * row["contribution"] / mass
    steps = ["Expand the formula and count each element.",
             "Multiply each atom count by its abridged standard atomic weight from the CIAAW periodic table.",
             f"Add the contributions to get a molar mass of {show(mass)} g/mol."]
    if composition:
        steps.append("Divide each element’s mass contribution by the total molar mass and multiply by 100.")
    return {"value": show(mass), "unit": "g/mol", "label": "Molar mass", "steps": steps, "rows": rows}


def ratio_result(values, numerator, denominator, formula, label, unit):
    top = number(values, *numerator[:2])
    bottom = number(values, *denominator[:2])
    result = show(top / bottom)
    return {"value": result, "unit": unit, "label": label, "steps": [
        f"Use {formula}.",
        f"Substitute {show(top)} {numerator[2]} for {numerator[1]} and {show(bottom)} {denominator[2]} for {denominator[1]}.",
        f"Divide to get {result} {unit}.",
    ]}


def calculate(kind, values):
    if kind in {"mass", "composition"}:
        return formula_result(values, composition=kind == "composition")
    if kind == "molarity":
        return ratio_result(values, ("moles", "amount of solute", "mol"), ("volume", "solution volume", "L"),
                            "C = n ÷ V", "Molarity", "mol/L")
    if kind == "moles":
        return ratio_result(values, ("mass", "sample mass", "g"), ("molar_mass", "molar mass", "g/mol"),
                            "n = m ÷ M", "Amount of substance", "mol")

    # Conservation of solute gives C₁V₁ = C₂V₂ as long as the solute is unchanged.
    initial = number(values, "initial", "initial concentration")
    volume = number(values, "volume", "initial volume")
    final = number(values, "final", "final volume")
    if final < volume:
        raise ValueError("Final volume must be at least the initial volume for a dilution.")
    result = show(initial * volume / final)
    return {"value": result, "unit": "mol/L", "label": "Final concentration", "steps": [
        "Start with C₁V₁ = C₂V₂ because dilution conserves the amount of solute.",
        "Rearrange to C₂ = C₁ × V₁ ÷ V₂. The two volumes use the same unit.",
        f"C₂ = {show(initial)} mol/L × {show(volume)} mL ÷ {show(final)} mL = {result} mol/L.",
    ]}
