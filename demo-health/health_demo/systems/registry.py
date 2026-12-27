"""Registry: the fixed register. Patients with their date of birth, cover, contact preference and the register's
safeguarding or vulnerability flag; practitioners with their role and specialty; locations (wards, beds, clinics);
organisations (payers, referring practices, care and transport providers); and the rules on who decides, AU-1 to AU-17.

Every other system reads the register and none changes it. Every operation here reads.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_authority import holders_of
from ..seed_common import long_date
from ..seed_registry import (age_on, beds_of_ward, cover_on, cover_sentence, flag_of, location_of, name_of, organisation_of,
                             patient_of, practitioner_of)

KEY = "registry"
TITLE = "Registry"
LINE = "The fixed register: patients, practitioners, locations (wards, beds, clinics) and organisations (practices, payers)."


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def looked_for(found_words, **filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if found_words:
        parts.append(f"any of the words {', '.join(sorted(found_words))}")
    return "; ".join(parts) or "everything"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The fixed register of the simulated hospital and clinic network. It holds the patients with their date of birth, "
        "their cover (a payer's cover with its dates, or a recorded choice to pay for themselves), their referring practice, "
        "their contact preference and, where one is recorded, the register's safeguarding or vulnerability flag with its "
        "reason; the practitioners with their role and specialty; the locations (the six wards of the hospital with their "
        "beds, and the three clinics); and the organisations (the three payers, the referring practices, and the care and "
        "transport providers). It also holds the rules on who decides, AU-1 to AU-17, with who holds each role they name. "
        "Every other system reads the register and none changes it. Every operation here reads. A flag "
        "is a record of the register, never a judgement."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    # ------------------------------------------------------------ patients
    def patient_whole(p: dict) -> dict:
        flag = flag_of(d(), p["id"])
        c = cover_on(p, today())
        return {**p, "added_by_the_organisation": {
            "age_in_whole_years": age_on(p, today()),
            "date_of_birth_written_out": long_date(p["date_of_birth"]),
            "cover_today": c,
            "cover_sentence": cover_sentence(d(), p, today()),
            "covers_written_out": [{"payer": name_of(d(), x.get("payer_id")) if x.get("payer_id") else "self-pay",
                                    "starts": long_date(x["starts_on"]) if x.get("starts_on") else None,
                                    "ends": long_date(x["ends_on"]) if x.get("ends_on") else None} for x in p.get("covers", [])],
            "practice": {"id": p.get("practice_id"), "name": name_of(d(), p.get("practice_id"))},
            "flag_sentence": flag["sentence"] if flag else f"The register holds no safeguarding or vulnerability flag for {p['id']}.",
        }}

    @reg(app, "get", "/patients", "list_patients", "List or search the patients",
         "List the patients the register holds: id, name, date_of_birth, covers (each with kind payer or self-pay, the payer's "
         "id, the start and the end; an end left empty runs on), practice_id, contact_preference, and flag_kind (safeguarding, "
         "vulnerability or empty) with flag_reason, the register's own words. Filters, all optional: words, a practice and "
         "flagged only. The words match any word, never all of them, over the id and the name; with no words everything is "
         "listed. A search that finds nothing answers 200 with an empty list and a sentence saying what was looked for. It "
         "reads only.")
    def list_patients(q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
                      practice_id: str | None = Query(None, description="Only patients of this practice, for example ORG-504."),
                      flagged_only: bool = Query(False, description="Only patients with a safeguarding or vulnerability flag.")):
        want = set(words(q))
        items = []
        for p in d().get("rg_patients", {}).values():
            if practice_id and p.get("practice_id") != practice_id.strip().upper():
                continue
            if flagged_only and not p.get("flag_kind"):
                continue
            if want and not want & set(words(f"{p['id']} {p.get('name', '')}")):
                continue
            items.append(p)
        what = looked_for(want, practice=practice_id, flagged_only="yes" if flagged_only else "")
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The register holds no patient that matches."))

    @reg(app, "get", "/patients/{patient_id}", "get_patient", "Get one patient with cover and flag",
         "Read one patient: id, name, date_of_birth, covers, practice_id, contact_preference, flag_kind and flag_reason. Under "
         "added_by_the_organisation: the age in whole years on the organisation date (a birthday on that date gives the new "
         "age), the date of birth written out, the cover in force on the organisation date with a sentence (a cover that ends "
         "on a date is in force on that date), each cover with its dates written out, the practice by name, and a sentence on "
         "the flag. The flag is a record of the register, never a judgement. An id the register does not hold answers 404 with "
         "the id written out. It reads only.")
    def get_patient(patient_id: str = Path(..., description="The patient id, for example PAT-1101.")):
        p = patient_of(d(), patient_id)
        if p is None:
            raise not_found("patient", patient_id.strip().upper(),
                            "The register holds no patient with that id. Nothing else was looked up.")
        return patient_whole(p)

    # ------------------------------------------------------------ practitioners
    @reg(app, "get", "/practitioners", "list_practitioners", "List the practitioners",
         "List the practitioners the register holds: id, name, role (consultant, ward manager, site manager, referral "
         "coordinator, waiting list coordinator, discharge coordinator, specialty doctor, pharmacist, occupational therapist, "
         "physiotherapist, safeguarding lead, patient flow manager), specialty (empty for a role with none) and place (a ward "
         "id or the hospital). Filters, all optional: a role and a specialty word, matched ignoring case; a specialty word "
         "matches any specialty that holds it. A list that finds nothing answers 200 with an empty list and a sentence. It "
         "reads only.")
    def list_practitioners(role: str | None = Query(None, description="Only practitioners with this role, for example consultant."),
                           specialty: str | None = Query(None, description="Only practitioners whose specialty holds this word, for example orthopaedics.")):
        items = [x for x in d().get("rg_practitioners", {}).values()
                 if (not role or flat(x.get("role")) == flat(role))
                 and (not specialty or flat(specialty) in flat(x.get("specialty")))]
        what = looked_for(set(), role=role, specialty=specialty)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The register holds no practitioner that matches."))

    @reg(app, "get", "/practitioners/{practitioner_id}", "get_practitioner", "Get one practitioner",
         "Read one practitioner: id, name, role, specialty and place, and under added_by_the_organisation the place by name "
         "when it is a ward. An id the register does not hold answers 404 with the id written out. It reads only.")
    def get_practitioner(practitioner_id: str = Path(..., description="The practitioner id, for example PRC-201.")):
        x = practitioner_of(d(), practitioner_id)
        if x is None:
            raise not_found("practitioner", practitioner_id.strip().upper(),
                            "The register holds no practitioner with that id. Nothing else was looked up.")
        return {**x, "added_by_the_organisation": {"place_name": name_of(d(), x.get("place")) or x.get("place")}}

    # ------------------------------------------------------------ locations
    @reg(app, "get", "/locations", "list_locations", "List the wards, beds and clinics",
         "List the locations the register holds: the wards (id, name, purpose, site, beds, ward_manager_id, adult_ward yes or "
         "no), the beds (id, name, ward_id) and the clinics (id, name). Filters, both optional: kind (ward, bed or clinic) and "
         "a ward id, which lists that ward's beds. A list that finds nothing answers 200 with an empty list and a sentence. The "
         "register holds where a bed is, not who is in it: the inpatient system holds occupancy. It reads only.")
    def list_locations(kind: str | None = Query(None, description="ward, bed or clinic. Leave empty for every location."),
                       ward_id: str | None = Query(None, description="Only the beds of this ward, for example WRD-36.")):
        items = [x for x in d().get("rg_locations", {}).values()
                 if (not kind or flat(x.get("kind")) == flat(kind).rstrip("s"))
                 and (not ward_id or x.get("ward_id") == ward_id.strip().upper())]
        what = looked_for(set(), kind=kind, ward=ward_id)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The register holds no location that matches."))

    @reg(app, "get", "/locations/{location_id}", "get_location", "Get one ward, bed or clinic",
         "Read one location: a ward (id, name, purpose, site, beds, ward manager, adult_ward), a bed (id, name, ward_id) or a "
         "clinic (id, name). Under added_by_the_organisation: for a ward, its bed ids and the ward manager by name; for a bed, "
         "its ward by name. An id the register does not hold answers 404 with the id written out. It reads only.")
    def get_location(location_id: str = Path(..., description="The location id, for example WRD-31, BED-3405 or CLN-41.")):
        x = location_of(d(), location_id)
        if x is None:
            raise not_found("location", location_id.strip().upper(),
                            "The register holds no ward, bed or clinic with that id. Nothing else was looked up.")
        added: dict = {}
        if x["kind"] == "ward":
            added = {"bed_ids": [b["id"] for b in beds_of_ward(d(), x["id"])],
                     "ward_manager": name_of(d(), x.get("ward_manager_id"))}
        elif x["kind"] == "bed":
            added = {"ward_name": name_of(d(), x.get("ward_id"))}
        return {**x, "added_by_the_organisation": added}

    # ------------------------------------------------------------ who decides
    @reg(app, "get", "/decision-rules", "get_decision_rules", "Get the rules on who decides, AU-1 to AU-17",
         "Read the rules on a decision made in the name of a member of staff: id (AU-1 to AU-17), title, text and decided_by, "
         "the roles the decision belongs to (empty for AU-1 to AU-3, which hold for every decision). Under roles: each role the "
         "rules name, the rules that name it, and its holders by id and name, a consultant with the specialty, a ward manager "
         "with the ward, and the billing officer and the revenue manager with the most each accepts for one claim. A change under "
         "these rules takes the id of the person who makes it. The people with an id from STF-9901 upward are not practitioners, "
         "and the list of practitioners does not hold them. It takes no argument and reads only.")
    def get_decision_rules():
        rules = list(d().get("rg_decision_rules", {}).values())
        roles = []
        for role in dict.fromkeys(r for rule in rules for r in rule["decided_by"]):
            held = [{k: x[k] for k in ("id", "name", "specialty", "place", "limit_in_words") if x.get(k)}
                    for x in holders_of(d(), role)]
            roles.append({"role": role, "decides_under": [x["id"] for x in rules if role in x["decided_by"]], "holders": held})
        return listing(rules, roles=roles, sentence=f"The rules on who decides are {rules[0]['id']} to {rules[-1]['id']}.")

    # ------------------------------------------------------------ organisations
    @reg(app, "get", "/organisations", "list_organisations", "List the organisations",
         "List the organisations the register holds: id, name and kind (payer, public; payer, private; referring practice; "
         "care home; community nursing; home care agency; patient transport; hospice). Filters, both optional: a kind word "
         "(payer matches both kinds of payer) and words over the id and the name, matching any word. A list that finds "
         "nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_organisations(kind: str | None = Query(None, description="A kind or a word of it, for example payer or referring practice."),
                           q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = [x for x in d().get("rg_organisations", {}).values()
                 if (not kind or flat(kind) in flat(x.get("kind")))
                 and (not want or want & set(words(f"{x['id']} {x.get('name', '')}")))]
        what = looked_for(want, kind=kind)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The register holds no organisation that matches."))

    @reg(app, "get", "/organisations/{organisation_id}", "get_organisation", "Get one organisation",
         "Read one organisation: id, name and kind. An id the register does not hold answers 404 with the id written out. It "
         "reads only.")
    def get_organisation(organisation_id: str = Path(..., description="The organisation id, for example ORG-504.")):
        x = organisation_of(d(), organisation_id)
        if x is None:
            raise not_found("organisation", organisation_id.strip().upper(),
                            "The register holds no organisation with that id. Nothing else was looked up.")
        return x

    return app
