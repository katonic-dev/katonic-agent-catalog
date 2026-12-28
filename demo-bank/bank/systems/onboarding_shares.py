"""Onboarding, part 4: the sums of an ownership chain. Registered on the onboarding app by onboarding.build.

A reader that draws the ownership chain of a business application gives the links it read in the documents: who holds
what share of which company, and the document that shows it. One operation works out what follows from those links:
for every owner, the share of the applicant company it holds along each chain (the shares multiplied along the chain)
and in all (the chains added); for every company in the chain, the shares its links list added up; every company
owner whose own owners no link shows; and whether each owner's share in all reaches the bank's threshold for a
beneficial owner. It reads the links as given, judges nothing else, decides nothing and saves nothing.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import BaseModel, Field

from ..common import Ctx, not_found, reg
from ..fields import FiniteNumber

LIMIT_CHAINS = 64


class Link(BaseModel):
    owner: str = Field(..., min_length=1, description="The holder of the shares, as the document writes the name.")
    kind: Literal["person", "company"] = Field(..., description="Whether the holder is a person or a company.")
    holds: str = Field(..., min_length=1, description="The company whose shares are held: the applicant company or a company "
                                                      "that is itself an owner in another link.")
    percent: FiniteNumber = Field(..., gt=0, le=100, description="The percent of the shares of that company the holder holds.")
    document_id: str = Field(..., min_length=1, description="The document of the application that shows the holding, for "
                                                            "example OND-1011-04.")


class Links(BaseModel):
    links: list[Link] = Field(default_factory=list, description="Every link of the ownership chain, one item each.")


def _key(name: str) -> str:
    return " ".join(str(name).casefold().split())


def _pct(value: float) -> str:
    return "%g" % round(value, 2)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    d = lambda: st.data
    app_p = Path(..., description="Application id, for example ONB-1011.")

    def threshold() -> float:
        rule = d()["onb_requirements"]["bank_rules"]["ownership_threshold"]
        return float(re.search(r"(\d+) percent", rule).group(1))

    @reg(app, "post", "/applications/{application_id}/ownership-shares", "work_out_ownership_shares",
         "Work out the shares along an ownership chain (reads only)",
         "Given a business application and the links of its ownership chain (each with the holder, whether it is a "
         "person or a company, the company it holds shares of, the percent and the document that shows it), work out "
         "the sums: for every owner, the share of the applicant company it holds along each chain (the percents "
         "multiplied along the chain) and in all (its chains added), and whether that reaches the bank's threshold "
         "for a beneficial owner (threshold_percent); for every company in the chain, its listed shares added up and "
         "whether they make 100 percent; and every company owner whose own owners no link shows (untraced). Each item "
         "has a plain sentence. Sums only: it judges nothing else, decides nothing and saves nothing. A document "
         "that is not the application's, or a chain that comes back to a company it passed, is refused with 422. An "
         "application id the system does not hold answers 404.")
    def work_out_ownership_shares(body: Links, application_id: str = app_p):
        a = d()["onb_applications"].get(application_id)
        if not a:
            raise not_found("application", application_id, "Use list_onboarding_applications to find ids.")
        docs = d()["onb_documents"].get(application_id, {})
        top = a["form"].get("company_name") or a["applicant"]
        faults = [f"{x.document_id} is not a document of {application_id}" for x in body.links
                  if x.document_id.strip().upper() not in docs]
        if faults:
            raise HTTPException(422, "The shares were not worked out: " + "; ".join(dict.fromkeys(faults)) + ". Nothing was saved.")
        shown, held_by = {_key(top): top}, {}
        kinds = {}
        for x in body.links:
            shown.setdefault(_key(x.owner), " ".join(x.owner.split()))
            shown.setdefault(_key(x.holds), " ".join(x.holds.split()))
            kinds.setdefault(_key(x.owner), x.kind)
            held_by.setdefault(_key(x.holds), []).append(x)
        chains = []

        def walk(company, path, percents, documents):
            for x in held_by.get(company, []):
                owner = _key(x.owner)
                if owner in path:
                    raise HTTPException(422, "The shares were not worked out: the chain from %s comes back to %s. Nothing "
                                             "was saved." % (top, shown[owner]))
                step = (path + [owner], percents + [x.percent], documents + [x.document_id.strip().upper()])
                chains.append(step)
                if len(chains) > LIMIT_CHAINS:
                    raise HTTPException(422, "The shares were not worked out: the links give more than %d chains. "
                                             "Nothing was saved." % LIMIT_CHAINS)
                if x.kind == "company":
                    walk(owner, *step)

        walk(_key(top), [_key(top)], [], [])
        limit = threshold()
        owners = {}
        for path, percents, documents in chains:
            share = 1.0
            for p in percents:
                share *= p / 100
            owner = path[-1]
            item = owners.setdefault(owner, {"owner": shown[owner], "kind": kinds[owner], "chains": []})
            item["chains"].append({"path": [shown[k] for k in path], "percents": percents, "documents": documents,
                                   "share_percent": round(share * 100, 2)})
        out = []
        for owner, item in owners.items():
            total = round(sum(c["share_percent"] for c in item["chains"]), 2)
            item["share_percent"] = total
            item["at_or_above_threshold"] = total >= limit
            ways = "; ".join("%s percent through %s" % (_pct(c["share_percent"]), ", ".join(c["path"][-2:0:-1]))
                             if len(c["path"]) > 2 else "%s percent directly" % _pct(c["share_percent"]) for c in item["chains"])
            item["sentence"] = ("%s holds %s percent of %s in all (%s), %s the threshold of %s percent."
                                % (item["owner"], _pct(total), top, ways, "at or above" if total >= limit else "below",
                                   _pct(limit)))
            out.append(item)
        reached = {k for path, _, _ in chains for k in path[:-1]}
        companies = []
        for company in [k for k in dict.fromkeys([_key(top)] + [k for path, _, _ in chains for k in path]) if k in held_by
                        and k in reached | {_key(top)}]:
            listed = round(sum(x.percent for x in held_by[company]), 2)
            companies.append({"company": shown[company], "shares_listed_percent": listed, "adds_up_to_100": abs(listed - 100) < 0.005,
                              "sentence": "The links list %s percent of the shares of %s%s." % (
                                  _pct(listed), shown[company], "" if abs(listed - 100) < 0.005 else ", not 100 percent")})
        untraced = [{"company": item["owner"], "share_percent": item["share_percent"],
                     "sentence": "No link shows who owns %s, which holds %s percent of %s in all." % (
                         item["owner"], _pct(item["share_percent"]), top)}
                    for owner, item in owners.items() if item["kind"] == "company" and owner not in held_by]
        apart = sorted({shown[k] for k in held_by if k not in reached and k != _key(top)})
        return {"application_id": application_id, "company": top, "threshold_percent": limit, "owners": out,
                "companies": companies, "untraced": untraced, "not_in_the_chain": apart,
                "sentence": "%d owner%s in the chain of %s; %d at or above the threshold of %s percent." % (
                    len(out), "" if len(out) == 1 else "s", top, sum(1 for x in out if x["at_or_above_threshold"]),
                    _pct(limit))}
