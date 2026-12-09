from math import exp, expm1, hypot, isfinite, log, log10

import pandas as pd

from .calculators import show

TITLES = {"ph": "Acid–base pH", "dilution": "Dilution and concentration", "rate": "Reaction rate"}
INPUT_LABELS = {
    "ph": {"acid": ("Acid concentration", "mol/L"), "acid_ml": ("Acid volume", "mL"),
           "base": ("Base concentration", "mol/L"), "base_ml": ("Added base volume", "mL")},
    "dilution": {"initial": ("Initial concentration", "mol/L"), "volume": ("Initial volume", "mL"),
                 "final": ("Final volume", "mL")},
    "rate": {"initial": ("Initial concentration", "mol/L"), "constant": ("Rate constant", "s⁻¹"),
             "time": ("Elapsed time", "s")},
}


def bounded(values, key, label, minimum, maximum):
    raw = values.get(key)
    try:
        value = float(raw)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f"Enter a number for {label}.") from None
    if isinstance(raw, bool) or not isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{label.capitalize()} must be between {show(minimum)} and {show(maximum)}.")
    return value


def grid(start, end):
    return [start + (end - start) * index / 60 for index in range(61)]


def chart(points, x_label, y_label, selected, fixed_y=None):
    series = pd.DataFrame(points, columns=["x", "y"]).drop_duplicates("x").sort_values("x")
    return {"points": series.to_dict("records"), "x_label": x_label, "y_label": y_label,
            "selected": selected, "domain": fixed_y, "x_range": [float(series.x.iloc[0]), float(series.x.iloc[-1])]}


def metric(label, value, unit=""):
    return {"label": label, "value": show(value) if isinstance(value, (int, float)) else value, "unit": unit}


def acid_base(values):
    acid = bounded(values, "acid", "acid concentration", 0.0001, 1)
    acid_ml = bounded(values, "acid_ml", "acid volume", 0.1, 1000)
    base = bounded(values, "base", "base concentration", 0.0001, 1)
    base_ml = bounded(values, "base_ml", "added base volume", 0, 2000)
    equivalence = acid * acid_ml / base

    def ph(volume):
        excess = (acid * acid_ml - base * volume) / (acid_ml + volume)
        # Charge balance gives [H+] - [OH-] = excess. At 25 °C, [H+][OH-] ≈ 10^-14.
        # Use the equivalent rationalized root on the basic side to avoid cancellation.
        root = hypot(excess, 2e-7)
        hydrogen = (excess + root) / 2 if excess >= 0 else 2e-14 / (root - excess)
        return -log10(hydrogen)

    result = ph(base_ml)
    end = max(equivalence * 1.7, base_ml, acid_ml)
    near = [equivalence * (1 + shift) for shift in (-0.05, -0.01, -0.001, 0, 0.001, 0.01, 0.05)]
    points = [(volume, ph(volume)) for volume in [*grid(0, end), *near, base_ml]]
    classification = "Neutral" if abs(result - 7) < 0.005 else "Acidic" if result < 7 else "Basic"
    return [metric("Final pH", result), metric("Solution", classification), metric("Equivalence volume", equivalence, "mL")], chart(
        points, "Added base (mL)", "pH", {"x": base_ml, "y": result}, [0, 14]), (
        "At equivalence, the acid and base supply equal amounts of H⁺ and OH⁻. The pH changes most rapidly near that point.")


def dilution(values):
    concentration = bounded(values, "initial", "initial concentration", 0.0001, 10)
    initial = bounded(values, "volume", "initial volume", 0.1, 2000)
    final = bounded(values, "final", "final volume", 0.1, 10000)
    if final < initial:
        raise ValueError("Final volume must be at least the initial volume for a dilution.")
    result = concentration * initial / final
    moles = concentration * initial / 1000
    end = max(final, initial * 1.2)
    points = [(volume, concentration * initial / volume) for volume in [*grid(initial, end), final]]
    return [metric("Final concentration", result, "mol/L"), metric("Solute amount", moles, "mol"), metric("Dilution factor", final / initial, "×")], chart(
        points, "Final volume (mL)", "Concentration (mol/L)", {"x": final, "y": result}), (
        "The solute amount stays constant. Doubling the solution volume halves its concentration.")


def reaction_rate(values):
    initial = bounded(values, "initial", "initial concentration", 0.0001, 10)
    constant = bounded(values, "constant", "rate constant", 0.000001, 10)
    time = bounded(values, "time", "elapsed time", 0.01, 86400)
    half_life = log(2) / constant

    def remaining(seconds):
        return initial * exp(-constant * seconds)

    result = remaining(time)
    early = grid(0, min(time, half_life * 8))
    points = [(seconds, remaining(seconds)) for seconds in [*grid(0, time), *early]]
    return [metric("Remaining reactant", result, "mol/L"), metric("Reactant consumed", -100 * expm1(-constant * time), "%"), metric("Half-life", half_life, "s")], chart(
        points, "Time (s)", "Reactant (mol/L)", {"x": time, "y": result}), (
        "The same fraction of reactant disappears in each half-life. Increasing k makes the concentration fall faster.")


MODELS = {"ph": acid_base, "dilution": dilution, "rate": reaction_rate}


def run(kind, values):
    metrics, series, interpretation = MODELS[kind](values)
    inputs = [metric(label, float(values[key]), unit) for key, (label, unit) in INPUT_LABELS[kind].items()]
    return {"kind": kind, "title": TITLES[kind], "metrics": metrics, "chart": series, "interpretation": interpretation, "inputs": inputs}
