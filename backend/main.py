from contextlib import asynccontextmanager
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, RootModel

from . import calculators, molecules, reactions, simulations, workspace


@asynccontextmanager
async def lifespan(_app):
    workspace.initialize()
    yield


app = FastAPI(title="ChemLab Cloud", version="1.0.0", lifespan=lifespan)


class Inputs(RootModel[dict[str, str | int | float | bool | None]]):
    """Named values submitted by the calculator and simulation forms."""


class Equation(BaseModel):
    equation: str = Field(min_length=1, max_length=400)


class EntryEdit(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=120)
    notes: str = Field(default="", max_length=5000)


class EntryCreate(EntryEdit):
    id: UUID
    kind: Literal["molecule", "experiment", "note"]
    source: str = Field(default="", max_length=40)
    inputs: Inputs | None = None


def workspace_owner(request: Request) -> str:
    return getattr(request.state, "workspace_owner", "")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/molecules")
def get_catalog():
    return molecules.catalog()


@app.get("/api/molecules/{slug}")
def get_molecule(slug: str, request: Request):
    if slug not in molecules.CATALOG:
        raise HTTPException(404, "That molecule is not in the catalog.")
    detail = molecules.molecule_detail(slug)
    workspace.record_activity("molecules", slug, detail["name"], detail["formula"], workspace_owner(request))
    return detail


@app.post("/api/calculate/{kind}")
def run_calculator(kind: Literal["mass", "molarity", "dilution", "composition", "moles"], inputs: Inputs):
    try:
        return calculators.calculate(kind, inputs.root)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@app.post("/api/simulations/{kind}")
def run_simulation(kind: Literal["ph", "dilution", "rate"], inputs: Inputs, request: Request):
    try:
        result = simulations.run(kind, inputs.root)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    metric = result["metrics"][0]
    detail = f"{metric['label']}: {metric['value']} {metric['unit']}".strip()
    workspace.record_activity("experiments", kind, result["title"], detail, workspace_owner(request))
    return result


@app.get("/api/reactions")
def list_reactions():
    return reactions.LIBRARY


@app.post("/api/reactions/balance")
def balance_equation(body: Equation):
    try:
        return reactions.balance(body.equation)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@app.get("/api/activity")
def get_activity(request: Request):
    return workspace.recent_activity(workspace_owner(request))


@app.get("/api/workspace")
def list_entries(request: Request):
    return workspace.list_entries(workspace_owner(request))


@app.post("/api/workspace", status_code=201)
def create_entry(body: EntryCreate, request: Request):
    snapshot = {}
    if body.kind == "molecule":
        if body.source not in molecules.CATALOG:
            raise HTTPException(422, "Choose a molecule from the catalog to save.")
        detail = molecules.molecule_detail(body.source)
        snapshot = {key: detail[key] for key in ("slug", "name", "formula", "weight", "atoms", "bonds", "groups")}
    if body.kind == "experiment":
        if body.source not in simulations.MODELS or body.inputs is None:
            raise HTTPException(422, "Run an experiment before saving its result.")
        try:
            snapshot = simulations.run(body.source, body.inputs.root)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
    if body.kind == "note" and not body.notes:
        raise HTTPException(422, "Write something in your research note before saving.")
    saved = workspace.save_entry(str(body.id), body.kind, body.title, body.notes, snapshot, workspace_owner(request))
    if saved is None:
        raise HTTPException(409, "This entry could not be saved. Close the form and try again.")
    return saved


@app.patch("/api/workspace/{entry_id}")
def edit_entry(entry_id: UUID, body: EntryEdit, request: Request):
    try:
        result = workspace.edit_entry(str(entry_id), body.title, body.notes, workspace_owner(request))
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if result is None:
        raise HTTPException(404, "This notebook entry could not be found.")
    return result


@app.delete("/api/workspace/{entry_id}", status_code=204)
def remove_entry(entry_id: UUID, request: Request):
    workspace.delete_entry(str(entry_id), workspace_owner(request))
