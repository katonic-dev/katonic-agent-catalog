"""Risk system, the register part: the risks of each risk unit, the key risk indicators with their readings, and the
incident log. These are reads only; the agents of the risk system measure them in their own reviews.
"""

from ..common import Ctx, listing, reg
from .shared import plural


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/risks", "list_risks", "List the risks of the register",
         "List the risks of the risk register: id, the risk unit (unit_id), title, category, the owner (owner_id), the "
         "controls of the control library that treat it (control_ids), the day it was last reviewed (last_reviewed_on), "
         "the day it was added (added_on) and status. No filter. It rates no risk and reads only.")
    def list_risks():
        items = list(d().get("rk_risks", {}).values())
        return listing(items, sentence=f"The register holds {plural(len(items), 'risk')}.")

    @reg(app, "get", "/indicators", "list_key_risk_indicators", "List the key risk indicators",
         "List the key risk indicators: id, the risk it watches (risk_id), title, the threshold, when a reading is a "
         "breach (over the threshold; a reading at the threshold is not over it) and the readings, each with the day "
         "it was taken and its value. No filter. It reads only.")
    def list_key_risk_indicators():
        items = list(d().get("rk_indicators", {}).values())
        return listing(items, sentence=f"The risk system holds {plural(len(items), 'key risk indicator')}.")

    @reg(app, "get", "/incidents", "list_incidents", "List the incident log",
         "List the incidents of the incident log: id, the risk it was logged against (risk_id), the day it was logged "
         "(logged_on), title and the loss in USD (loss_usd). No filter. It reads only.")
    def list_incidents():
        items = list(d().get("rk_incidents", {}).values())
        return listing(items, sentence=f"The incident log holds {plural(len(items), 'incident')}.")
