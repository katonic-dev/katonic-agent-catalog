"""Model registry, the base. The model registry: the machine learning models the company has built, each with its owner,
their registry entries and evaluation results, their deployment records and monitoring metrics, and the profiles of
their training data. The base holds the models; each agent's part registers its own operations on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_models import SET
from .shared import parts_of

KEY = "models"
TITLE = "Model registry"
LINE = (
    "The model registry: the machine learning models the company has built, each with its owner, their "
    "registry entries and evaluation results, their deployment records and monitoring metrics, and the "
    "profiles of their training data.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The model registry of the simulated company. It holds the machine learning models, each with its owner. "
        "Beside them it holds the records each agent reads, under added_by_the_company with every rule measured. "
        "The saves are drafts for a named person. A model record is signed only by an operation marked (change), "
        "in the name of a member of staff: get_models_authority_rules says who decides. No operation retrains, "
        "deploys or withdraws a model."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/models", "list_models", "List the models",
         "List the models the model registry system holds, each with these fields: id, name, owner_id. No filter. "
         "It reads only.")
    def list_models():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} models.")

    @reg(app, "get", "/models/{model_id}", "get_model", "Get one model",
         "Read one model with these fields: id, name, owner_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_model(model_id: str = Path(..., description="The model id, for example DTM-1.")):
        record = d().get(SET, {}).get(model_id.strip().upper())
        if record is None:
            raise not_found("model", model_id.strip().upper(),
                            "The models are DTM-1 to DTM-4.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
