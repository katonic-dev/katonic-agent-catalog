"""Seed of the council system, part 2: public consultations (CST-) with the themes the engagement team set for each, and
the responses (CSR-) as people wrote them.

A consultation gives its title, the question asked, the day it opened and the day it closes, and its themes. A response
gives who sent it (a resident, a business or an organisation), the day it was received and its text. The system says
which responses count (received on or before the closing day) and which came late. It does not read the text. Nothing
here closes a consultation or publishes a result.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead


def _response(today, rid, who, received_ago, text):
    return {"id": rid, "respondent": who, "received_on": d_ago(today, received_ago), "text": text}


def consultation_records(today: date) -> list[dict]:
    r = lambda *a: _response(today, *a)  # noqa: E731
    return [
        {"id": "CST-4401", "title": "Ferry Row market opening hours",
         "question": "Should Ferry Row market stay open until 22:00 on weekdays?",
         "opened_on": d_ago(today, 40), "closes_on": d_ago(today, 10), "run_by": "the Markets team",
         "themes": [{"id": "T1", "theme": "Longer evening opening"}, {"id": "T2", "theme": "Noise and disturbance at night"},
                    {"id": "T3", "theme": "Parking and traffic"}],
         "responses": [
             r("CSR-4411", "a resident", 30, "I welcome later opening on Fridays. It would let me shop after work."),
             r("CSR-4412", "a resident", 28, "The stalls packing up at 22:00 will keep my children awake. The vans are loud."),
             r("CSR-4413", "a business", 25, "Later opening will bring more trade to the cafes on Ferry Row. Please make it "
                                             "every weekday."),
             r("CSR-4414", "a resident", 20, "There is already nowhere to park on market days. Later hours will make it worse."),
             r("CSR-4415", "an organisation", 12, "We support later opening if the council limits van noise after 21:00."),
         ]},
        {"id": "CST-4402", "title": "Heron Close park play area design",
         "question": "What should the new play area at Heron Close park include?",
         "opened_on": d_ago(today, 35), "closes_on": d_ago(today, 5), "run_by": "the Parks and Open Spaces team",
         "themes": [{"id": "T1", "theme": "Equipment for younger children"}, {"id": "T2", "theme": "Equipment for older children"},
                    {"id": "T3", "theme": "Seating and shade"}, {"id": "T4", "theme": "Access for wheelchair users"}],
         "responses": [
             r("CSR-4421", "a resident", 30, "Please include swings for toddlers. My two-year-old has nothing to play on."),
             r("CSR-4422", "a resident", 22, "Teenagers need somewhere to go. A climbing frame would help."),
             r("CSR-4423", "a resident", 15, "The benches are broken and there is no shade in summer."),
             r("CSR-4424", "a resident", 6, "My son uses a wheelchair and cannot reach any of the equipment."),
             r("CSR-4425", "a resident", 3, "Add a zip wire for the older children."),
             r("CSR-4426", "a resident", 4, "More bins please."),
         ]},
        {"id": "CST-4403", "title": "Kiln Quarter conservation area appraisal",
         "question": "Do you agree with the draft appraisal of the Kiln Quarter conservation area?",
         "opened_on": d_ago(today, 16), "closes_on": d_ahead(today, 14), "run_by": "the Conservation team",
         "themes": [{"id": "T1", "theme": "Protecting historic shopfronts"}, {"id": "T2", "theme": "The height of new buildings"},
                    {"id": "T3", "theme": "The cost of repairs to owners"}],
         "responses": [
             r("CSR-4431", "a resident", 12, "The old shopfronts on Kiln Terrace must be kept."),
             r("CSR-4432", "a business", 8, "Owners cannot afford the timber windows the appraisal asks for."),
             r("CSR-4433", "a resident", 2, "Nothing new should be built higher than three storeys."),
         ]},
        {"id": "CST-4404", "title": "Northgate depot opening times",
         "question": "When should the Northgate recycling depot be open to the public?",
         "opened_on": d_ago(today, 33), "closes_on": d_ago(today, 3), "run_by": "the Waste and Recycling team",
         "themes": [{"id": "T1", "theme": "Opening earlier in the morning"}, {"id": "T2", "theme": "Opening at weekends"},
                    {"id": "T3", "theme": "Queues at the entrance"}],
         "responses": [
             r("CSR-4441", "a resident", 25, "Please open at 07:00 so I can go before work."),
             r("CSR-4442", "a resident", 18, "Opening at the weekend would help families."),
             r("CSR-4443", "a resident", 9, "The council should spend the money on street lighting instead."),
             r("CSR-4444", "a business", 4, "The queue on the access road blocks the bus stop."),
         ]},
    ]


def build_council_consultations(today: date) -> dict:
    from .seed_council_consultation_texts import build_consultation_texts, more_consultations
    return {"cn_consultations": {r["id"]: r for r in consultation_records(today) + more_consultations(today)},
            **build_consultation_texts(today)}
