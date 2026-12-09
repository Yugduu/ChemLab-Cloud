import json
import logging
from functools import lru_cache
from pathlib import Path

CATALOG = {
    "water": ("Water", "O", "A bent, polar molecule with two hydrogen atoms bonded to oxygen."),
    "glucose": ("Glucose", "OC[C@H]1O[C@@H](O)[C@H](O)[C@@H](O)[C@@H]1O", "The cyclic β-D-glucopyranose form of glucose, a simple sugar."),
    "caffeine": ("Caffeine", "Cn1c(=O)c2c(ncn2C)n(C)c1=O", "A nitrogen-containing molecule found in coffee and tea."),
    "ethanol": ("Ethanol", "CCO", "A two-carbon alcohol with a terminal hydroxyl group."),
    "methane": ("Methane", "C", "The simplest hydrocarbon, with four bonds arranged around one carbon."),
    "benzene": ("Benzene", "c1ccccc1", "An aromatic molecule with six carbon atoms in a ring."),
    "acetic-acid": ("Acetic acid", "CC(=O)O", "The carboxylic acid responsible for the sour taste of vinegar."),
}

GROUPS = {
    "Alcohol": "[OX2H][CX4]",
    "Carboxylic acid": "[CX3](=[OX1])[OX2H1]",
    "Amide-like carbonyl": "[#6X3](=[OX1])[#7]",
    "Aromatic ring": "[a;R]",
    "Hemiacetal": "[CX4]([OX2H1])([OX2][#6])",
}
REFERENCE = json.loads(Path(__file__).with_name("data").joinpath("reference_molecules.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def rdkit_modules():
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors
        from rdkit.Chem.Draw import rdMolDraw2D
    except (ImportError, OSError) as error:
        logging.getLogger(__name__).warning("Native RDKit unavailable. Using the bundled reference catalog (%s).", error)
        return None
    return Chem, AllChem, Descriptors, rdMolDescriptors, rdMolDraw2D


def catalog():
    return [{"slug": slug, "name": name, "formula": REFERENCE[slug]["formula"]}
            for slug, (name, _, _) in CATALOG.items()]


def draw(rdMolDraw2D, molecule, dark=False):
    canvas = rdMolDraw2D.MolDraw2DSVG(450, 330)
    options = canvas.drawOptions()
    options.clearBackground = False
    options.padding = 0.18
    if dark:
        options.updateAtomPalette({0: (0.87, 0.91, 0.99), 6: (0.87, 0.91, 0.99),
                                   7: (0.52, 0.69, 1.0), 8: (1.0, 0.51, 0.55)})
    rdMolDraw2D.PrepareAndDrawMolecule(canvas, molecule)
    canvas.FinishDrawing()
    return canvas.GetDrawingText()


@lru_cache(maxsize=len(CATALOG))
def molecule_detail(slug):
    name, smiles, description = CATALOG[slug]
    modules = rdkit_modules()
    if not modules:
        return {**REFERENCE[slug], "description": description}
    Chem, AllChem, Descriptors, rdMolDescriptors, rdMolDraw2D = modules
    molecule = Chem.MolFromSmiles(smiles)
    explicit = Chem.AddHs(molecule)
    # ETKDG produces a representative 3D conformer. Explicit H atoms are part of it.
    parameters = AllChem.ETKDGv3()
    parameters.randomSeed = 42
    structure = None
    if AllChem.EmbedMolecule(explicit, parameters) == 0:
        if AllChem.MMFFHasAllMoleculeParams(explicit):
            AllChem.MMFFOptimizeMolecule(explicit)
        elif AllChem.UFFHasAllMoleculeParams(explicit):
            AllChem.UFFOptimizeMolecule(explicit)
        structure = Chem.MolToMolBlock(explicit)

    return {
        "slug": slug, "name": name, "description": description, "smiles": Chem.MolToSmiles(molecule),
        "formula": rdMolDescriptors.CalcMolFormula(molecule), "weight": round(Descriptors.MolWt(molecule), 3),
        "atoms": explicit.GetNumAtoms(), "bonds": explicit.GetNumBonds(),
        "groups": [label for label, pattern in GROUPS.items() if molecule.HasSubstructMatch(Chem.MolFromSmarts(pattern))],
        "svg": {"light": draw(rdMolDraw2D, molecule), "dark": draw(rdMolDraw2D, molecule, dark=True)},
        "structure": structure, "structure_source": "Representative RDKit ETKDG conformer.",
    }
