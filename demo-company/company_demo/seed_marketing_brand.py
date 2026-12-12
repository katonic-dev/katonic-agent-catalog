"""Seed of the marketing system, part 1: what every marketing agent must respect.

The brand guide's wording and voice rules BRW-1 to BRW-12, the visual identity as text (the colours VIC-1 to VIC-5 and the
logo files LGF-1 to LGF-4), the channels CHN-1 to CHN-6 with their length limits, the register of the company's brand names
and web domains BNR-7101 to BNR-7108, the product messaging PMS-1701 to PMS-1709 (one record for each product of the sales
system's price book), the claims register MCL-7201 to MCL-7224 and the sources on file SRC-7251 to SRC-7264.

A brand name or domain that the legal system's IP register holds names that entry (`legal_ip_id`) and holds no date or
holder of its own: the read takes them from `lg_ip_rights` through the store. A customer reference a claim rests on is the
sales system's (`sl_references`), named by the case note that is the claim's source.

Every date is written as it falls with the company date 30 Nov 2026 and moves with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_registry import written_to_date

# ------------------------------------------------------------------ the brand guide
BRAND_RULES = [
    ("BRW-1", "tone", "Write plainly, as one trade professional to another: short sentences, the active voice, the reader "
                      "addressed as you, and no exclamation marks."),
    ("BRW-2", "the company's name", "Write the company's name as Tarnwell in running text, or Tarnwell Group where the "
                                    "group is meant. Never write TARNWELL in capitals in running text; the capitals are "
                                    "the word mark's alone."),
    ("BRW-3", "words the company does not use", "The company does not use these words or phrases in anything it writes: "
                                                "guaranteed, guarantee, best, number one, world-class, leading, "
                                                "unbeatable, revolutionary, cheapest, never leaks, maintenance-free."),
    ("BRW-4", "no promised result", "No result is promised to a reader: no saving, ranking, number of visitors, sales "
                                    "figure or outcome on site is promised."),
    ("BRW-5", "product names", "A product is named as the sales system's price book names it, with the size after a space "
                               "and in millimetres (press-fit elbow 22 mm). A product that is not promoted is not named."),
    ("BRW-6", "figures", "A figure is written in digits with its unit after a space (16 bar, 120 kg, 25 years), a "
                         "percentage with the sign (30%). A number with one of the units %, per cent, bar, kg, years, "
                         "months, weeks, days, hours, minutes, seconds or cycles, or an amount in USD, is a figure; a size "
                         "in millimetres or metres and a number in an id are not. Every figure in a piece is the figure of "
                         "a claim of the register that is usable that day."),
    ("BRW-7", "claims", "A claim is used only while it is approved and in date, with its source on file and a named "
                        "approver. A claim that names a competitor needs, in addition, the sign-off of the legal team. A "
                        "claim whose figure differs from its source is not used until the two agree."),
    ("BRW-8", "spelling", "UK spelling: colour, aluminium, centre, fibre, organisation, catalogue, grey, licence (the "
                          "noun)."),
    ("BRW-9", "people and customers", "A customer is named only when the sales system holds a reference for it with "
                                      "consent to that use, in date. No person outside the company is named, and no "
                                      "contact detail of anyone is written."),
    ("BRW-10", "length", "Each channel has a length limit (CHN-1 to CHN-6). A piece is within the limit when its length is "
                         "at or below it."),
    ("BRW-11", "dates", "A date is written as the day, the month in three letters and the year, with no weekday."),
    ("BRW-12", "nothing is published here", "Nothing is published, posted, scheduled or sent from the marketing system. A "
                                            "named person approves a piece before it is published, outside this system."),
]
BARRED_WORDS = ["guaranteed", "guarantee", "best", "number one", "world-class", "leading", "unbeatable", "revolutionary",
                "cheapest", "never leaks", "maintenance-free"]
US_SPELLINGS = {"color": "colour", "colors": "colours", "aluminum": "aluminium", "center": "centre", "centers": "centres",
                "fiber": "fibre", "organization": "organisation", "catalog": "catalogue", "gray": "grey", "license": "licence"}
FIGURE_UNITS = ["%", "per cent", "bar", "kg", "years", "months", "weeks", "days", "hours", "minutes", "seconds", "cycles",
                "USD"]

COLOURS = [
    ("VIC-1", "Tarnwell Slate", "#2F3E4C", "47, 62, 76", "The main colour: the word mark, headings and the product sheet band."),
    ("VIC-2", "Ferry Blue", "#1F6FA8", "31, 111, 168", "Links, the button of a web page and the second band of a chart."),
    ("VIC-3", "Brass", "#B8872E", "184, 135, 46", "A line under a heading and the first band of a chart; never for text."),
    ("VIC-4", "Chalk", "#F4F1EA", "244, 241, 234", "The page behind text in print and on screen."),
    ("VIC-5", "Signal Red", "#C0392B", "192, 57, 43", "Warnings and safety notes only."),
]
LOGOS = [
    ("LGF-1", "tarnwell-logo-primary.svg", "The word mark with the TW device, Tarnwell Slate on Chalk or white.",
     "30 mm in print, 120 pixels on screen", "The height of the T on every side."),
    ("LGF-2", "tarnwell-logo-reversed.svg", "The word mark and device in white, on Tarnwell Slate or Ferry Blue only.",
     "30 mm in print, 120 pixels on screen", "The height of the T on every side."),
    ("LGF-3", "tarnwell-device-only.svg", "The TW device alone, for a social account's picture and the corner of a "
     "product sheet.", "10 mm in print, 40 pixels on screen", "Half the device's width on every side."),
    ("LGF-4", "tarnwell-services-lockup.svg", "The word mark with Services under it, for the installation, maintenance and "
     "commissioning services only.", "35 mm in print, 140 pixels on screen", "The height of the T on every side."),
]
CHANNELS = [
    ("CHN-1", "blog post", 1200, "words"), ("CHN-2", "case study", 1000, "words"), ("CHN-3", "product sheet", 400, "words"),
    ("CHN-4", "newsletter", 800, "words"), ("CHN-5", "social post", 700, "characters"),
    ("CHN-6", "trade press advertisement", 120, "words"),
]


def brand_rules() -> dict:
    out = {}
    for rid, topic, text in BRAND_RULES:
        rec = {"id": rid, "kind": "brand guide", "topic": topic, "text": text}
        if rid == "BRW-3":
            rec["words"] = list(BARRED_WORDS)
        if rid == "BRW-6":
            rec["units"] = list(FIGURE_UNITS)
        if rid == "BRW-8":
            rec["spellings"] = dict(US_SPELLINGS)
        out[rid] = rec
    return out


# ------------------------------------------------------------------ brand names and web domains
def brand_register(today: date) -> dict:
    w = lambda written: written_to_date(today, written) if written else None  # noqa: E731

    def b(bid, name, kind, legal_ip_id=None, status=None, registered=None, renewal=None, holder=None, note=None):
        return {"id": bid, "name": name, "kind": kind, "legal_ip_id": legal_ip_id, "status": status,
                "registered_on": w(registered), "renewal_date": w(renewal), "holder_entity_id": holder, "note": note}

    rows = [
        b("BNR-7101", "TARNWELL", "word mark", legal_ip_id="IPR-4901"),
        b("BNR-7102", "TW", "device mark", legal_ip_id="IPR-4905"),
        b("BNR-7103", "FERRY ROW", "word mark", legal_ip_id="IPR-4912"),
        b("BNR-7104", "Tarnwell Fittings", "trade name", legal_ip_id="IPR-4906"),
        b("BNR-7105", "tarnwell-services.example", "web domain", legal_ip_id="IPR-4902",
          note="The address of the services pages and the services newsletter."),
        b("BNR-7106", "tarnwell-fittings.example", "web domain", legal_ip_id="IPR-4904",
          note="The address of the product pages."),
        b("BNR-7107", "tarnwell-group.example", "web domain", status="registered", registered="11 Aug 2016",
          renewal="11 Aug 2027", holder="ENT-1", note="The group's own pages and the press notes."),
        b("BNR-7108", "tarnwell-trade.example", "web domain", status="lapsed", registered="2 Oct 2021", renewal="2 Oct 2026",
          holder="ENT-2", note="Used for the trade counter offers, which have ended; not renewed."),
    ]
    return {r["id"]: r for r in rows}


# ------------------------------------------------------------------ sources on file
def sources(today: date) -> dict:
    w = lambda written: written_to_date(today, written)  # noqa: E731

    def s(sid, kind, title, issued_by, issued, figures=(), reference=None, summary=""):
        return {"id": sid, "kind": kind, "title": title, "issued_by": issued_by, "issued_on": w(issued),
                "summary": summary, "figures": [{"key": k, "value": v, "unit": u, "text": t} for k, v, u, t in figures],
                "reference_id": reference}

    rows = [
        s("SRC-7251", "test report", "Pressure test of press-fit elbows 22 mm", "the Tarnwell test laboratory (CC-112)",
          "20 Feb 2026", [("elbow working pressure", 16, "bar", "Rated working pressure 16 bar; burst above 64 bar.")],
          summary="Twenty elbows held at 16 bar for 24 hours with no loss of pressure."),
        s("SRC-7252", "test report", "Joint make-up time, press-fit range 22 mm", "the Tarnwell test laboratory (CC-112)",
          "4 Mar 2026", [("joint make-up time", 10, "seconds", "Each of 50 joints was made in under 10 seconds.")],
          summary="Fifty joints made with a standard battery press tool, timed from the jaw closing to the tool's signal."),
        s("SRC-7253", "test report", "Pressure cycling of press-fit tees 22 mm", "the Tarnwell test laboratory (CC-112)",
          "18 Mar 2026", [("tee pressure cycles", 1000, "cycles", "No joint failed in 1,000 cycles from 0 to 16 bar.")],
          summary="Ten tees cycled between nought and 16 bar."),
        s("SRC-7254", "standard", "MSB 4410, press-fit joints in copper pipe", "the Meridia Standards Board (simulated)",
          "1 Jul 2024", summary="The standard press-fit fittings of 15 mm to 35 mm are made and tested to in Meridia. A "
                                "certificate of the Board, held by the quality team, covers the elbows and tees."),
        s("SRC-7255", "test report", "Isolation and legacy valves, shut-off and pressure", "the Tarnwell test laboratory "
          "(CC-112)", "9 Jan 2026", [("isolation valve pressure", 20, "bar", "Rated to 20 bar; shut-off in a quarter turn.")],
          summary="Isolation valves 22 mm and legacy valves 15 mm closed under flow; shut-off in a quarter turn."),
        s("SRC-7256", "test report", "Isolation valve service life, accelerated ageing", "Ilvane Test House (simulated)",
          "30 Oct 2023", [("isolation valve service life", 25, "years", "An expected service life of 25 years in a sealed "
                                                                       "heating system.")],
          summary="An outside test house's ageing test. The report was valid for three years from its date."),
        s("SRC-7257", "test report", "Load test of the heavy wall bracket", "the Tarnwell test laboratory (CC-112)",
          "14 Apr 2026", [("heavy bracket load per fixing", 100, "kg", "Safe working load 100 kg per fixing, with a "
                                                                      "safety factor of 3.")],
          summary="Brackets loaded on a concrete wall with the fixings the product sheet names."),
        s("SRC-7258", "test report", "Salt spray test of zinc plated brackets", "the Tarnwell test laboratory (CC-112)",
          "6 May 2026", [("bracket salt spray hours", 500, "hours", "No red rust after 500 hours of neutral salt spray.")],
          summary="Brackets from three batches of the finishing line."),
        s("SRC-7259", "test report", "Pipe support channel, load and material", "the Tarnwell test laboratory (CC-112)",
          "22 Jun 2026", [("channel load per metre", 250, "kg", "250 kg per metre with supports 1 m apart."),
                          ("channel recycled steel", 90, "%", "The mill certificate gives 90% recycled steel.")],
          summary="Channel loaded between supports; the steel's content taken from the mill's certificate."),
        s("SRC-7260", "test report", "Installation time, Tarnwell and Ostrell Fittings elbows compared", "the Tarnwell test "
          "laboratory (CC-112)", "2 Sep 2026", [("elbow install time against Ostrell", 30, "%", "Tarnwell elbows were "
                                                                                              "fitted 30% faster on "
                                                                                              "average.")],
          summary="Two fitters fitted 40 elbows of each make on the same rig."),
        s("SRC-7261", "procedure", "Installation method statement procedure", "Tarnwell Services (ENT-3)", "1 Feb 2025",
          summary="Every installation job starts from a written method statement agreed with the site."),
        s("SRC-7262", "service standard", "Tarnwell Services service standard", "Tarnwell Services (ENT-3)", "1 Apr 2026",
          [("maintenance booking notice", 14, "days", "Planned visits are booked at least 14 days ahead."),
           ("commissioning visit within", 5, "days", "A commissioning visit is offered within 5 days of the request.")],
          summary="What the services company commits to for maintenance and commissioning."),
        s("SRC-7263", "company record", "The company's history note", "the executive office (DEP-25)", "15 Jan 2026",
          [("years making fittings", 40, "years", "The first fittings were made in Meridia 40 years ago.")],
          summary="The note the company secretary keeps for the annual report."),
        s("SRC-7264", "price check", "Bracket prices on merchant price lists", "the marketing team (EMP-3472)",
          "9 Nov 2026", [("bracket price against Selsmere", 2.0, "USD", "Selsmere Supports' heavy bracket, box of 20, "
                                                                         "was USD 2.00 dearer on each list.")],
          summary="Three merchants' published trade price lists, read on the same day."),
        s("SRC-7265", "customer reference case note", "Case note of the Corve Valley Housing reference visit", "the marketing "
          "team (EMP-3471)", "20 May 2026", [("Corve Valley blocks fitted", 9, "weeks", "Twelve blocks were fitted in 9 weeks.")],
          reference="CRF-2701", summary="Written after the site visit the customer agreed to; the customer read and agreed "
                                        "the note."),
        s("SRC-7266", "customer reference case note", "Case note of the Nancledra Utilities reference call", "the marketing "
          "team (EMP-3471)", "4 Jul 2026", [("Nancledra callouts cut", 40, "%", "Unplanned callouts fell by 40% in the "
                                                                                "first year.")],
          reference="CRF-2703", summary="Written after the reference call; the customer has not yet read the note."),
    ]
    return {r["id"]: r for r in rows}


# ------------------------------------------------------------------ the claims register
def claims(today: date) -> dict:
    w = lambda written: written_to_date(today, written) if written else None  # noqa: E731

    def c(cid, products, text, phrases, figure, source, status, approver=None, approved=None, expires=None, kind="product",
          names_competitor=None, legal=None, withdrawn=None, because=None, submitted=None):
        fig = None
        if figure:
            key, value, unit = figure
            fig = {"key": key, "value": value, "unit": unit}
        return {"id": cid, "text": text, "kind": kind, "products": list(products), "phrases": list(phrases), "figure": fig,
                "source_id": source, "approved_by": approver, "approved_on": w(approved), "expires_on": w(expires),
                "status": status, "names_competitor": names_competitor,
                "legal_sign_off": ({"by": legal[0], "on": w(legal[1])} if legal else None),
                "withdrawn_on": w(withdrawn), "withdrawn_because": because, "submitted_on": w(submitted)}

    rows = [
        c("MCL-7201", ["PRD-1701"], "Tarnwell press-fit elbows are rated to 16 bar working pressure.",
          ["rated to 16 bar", "16 bar working pressure"], ("elbow working pressure", 16, "bar"), "SRC-7251", "approved",
          "EMP-3028", "12 Mar 2026", "12 Mar 2027"),
        c("MCL-7202", ["PRD-1701", "PRD-1702"], "A press-fit joint is made in under 10 seconds with a standard press tool.",
          ["under 10 seconds", "in 10 seconds"], ("joint make-up time", 10, "seconds"), "SRC-7252", "approved", "EMP-3470",
          "20 Mar 2026", "20 Mar 2027"),
        c("MCL-7203", ["PRD-1702"], "Tarnwell press-fit tees are tested to 1,000 pressure cycles.",
          ["1,000 pressure cycles", "1000 pressure cycles"], ("tee pressure cycles", 1000, "cycles"), "SRC-7253", "approved",
          "EMP-3028", "2 Apr 2026", "2 Apr 2027"),
        c("MCL-7204", ["PRD-1701", "PRD-1702"], "Tarnwell press-fit elbows and tees are made and tested to MSB 4410, the "
          "Meridia standard for press-fit joints in copper pipe.", ["MSB 4410"], None, "SRC-7254", "approved", "EMP-3028",
          "15 Jul 2024", "15 Jul 2027", kind="standard"),
        c("MCL-7205", ["PRD-1703", "PRD-1709"], "The isolation valve shuts off fully in a quarter turn.",
          ["quarter turn"], None, "SRC-7255", "approved", "EMP-3028", "20 Jan 2026", "20 Jan 2027"),
        c("MCL-7206", ["PRD-1703"], "Isolation valves have an expected service life of 25 years in a sealed heating system.",
          ["service life of 25 years", "25 years of service", "lasts 25 years"], ("isolation valve service life", 25, "years"),
          "SRC-7256", "expired", "EMP-3470", "15 Nov 2023", "31 Oct 2026"),
        c("MCL-7207", ["PRD-1703"], "Isolation valves are rated to 20 bar.", ["rated to 20 bar"],
          ("isolation valve pressure", 20, "bar"), "SRC-7255", "approved", "EMP-3028", "20 Jan 2026", "20 Jan 2027"),
        c("MCL-7208", ["PRD-1704"], "The heavy wall bracket holds 120 kg per fixing.", ["120 kg per fixing", "holds 120 kg"],
          ("heavy bracket load per fixing", 120, "kg"), "SRC-7257", "approved", "EMP-3470", "28 Apr 2026", "28 Apr 2027"),
        c("MCL-7209", ["PRD-1704"], "Heavy wall brackets are zinc plated for indoor and sheltered outdoor use.",
          ["zinc plated"], None, "SRC-7258", "approved", "EMP-3028", "15 May 2026", "15 May 2027"),
        c("MCL-7210", ["PRD-1704"], "Heavy wall brackets show no red rust after a 500 hours salt spray test.",
          ["500 hours salt spray", "500 hours of salt spray"], ("bracket salt spray hours", 500, "hours"), "SRC-7258",
          "approved", "EMP-3028", "15 May 2026", "15 May 2027"),
        c("MCL-7211", ["PRD-1705"], "Pipe support channel carries 250 kg per metre with supports 1 m apart.",
          ["250 kg per metre"], ("channel load per metre", 250, "kg"), "SRC-7259", "approved", "EMP-3028", "1 Jul 2026",
          "1 Jul 2027"),
        c("MCL-7212", ["PRD-1705"], "Pipe support channel is cut to length on site with a standard hacksaw.",
          ["cut to length on site"], None, "SRC-7259", "approved", "EMP-3470", "1 Jul 2026", "1 Jul 2027"),
        c("MCL-7213", ["PRD-1701"], "Tarnwell press-fit elbows are fitted 30% faster than Ostrell Fittings' elbows.",
          ["30% faster", "faster than Ostrell"], ("elbow install time against Ostrell", 30, "%"), "SRC-7260", "approved",
          "EMP-3470", "10 Sep 2026", "10 Sep 2027", kind="comparative", names_competitor="Ostrell Fittings"),
        c("MCL-7214", ["PRD-1701"], "Tarnwell press-fit elbows never leak.", ["never leak"], None, "SRC-7251", "withdrawn",
          "EMP-3470", "12 Mar 2026", "12 Mar 2027", withdrawn="2 Jun 2026",
          because="an absolute claim that no test can support; BRW-3 bars the words"),
        c("MCL-7215", ["PRD-1706"], "Tarnwell installation crews work to a written method statement on every site.",
          ["written method statement"], None, "SRC-7261", "approved", "EMP-3046", "10 Feb 2025", "10 Feb 2027",
          kind="service"),
        c("MCL-7216", ["PRD-1706"], "Corve Valley Housing had twelve blocks fitted by Tarnwell crews in 9 weeks.",
          ["twelve blocks", "in 9 weeks"], ("Corve Valley blocks fitted", 9, "weeks"), "SRC-7265", "approved", "EMP-3470",
          "28 May 2026", "14 May 2027", kind="customer"),
        c("MCL-7217", ["PRD-1707"], "Planned maintenance visits are booked at least 14 days ahead.",
          ["at least 14 days ahead", "14 days ahead"], ("maintenance booking notice", 14, "days"), "SRC-7262", "approved",
          "EMP-3054", "10 Apr 2026", "10 Apr 2027", kind="service"),
        c("MCL-7218", ["PRD-1707"], "Nancledra Utilities cut unplanned callouts by 40% in the first year of planned "
          "maintenance.", ["unplanned callouts by 40%", "cut unplanned callouts"], ("Nancledra callouts cut", 40, "%"),
          "SRC-7266", "waiting for approval", kind="customer", submitted="6 Jul 2026"),
        c("MCL-7219", ["PRD-1708"], "Every commissioning visit ends with a signed commissioning certificate.",
          ["signed commissioning certificate"], None, "SRC-7262", "approved", "EMP-3054", "10 Apr 2026", "10 Apr 2027",
          kind="service"),
        c("MCL-7220", ["PRD-1708"], "A commissioning visit is offered within 5 days of the request.", ["within 5 days"],
          ("commissioning visit within", 5, "days"), "SRC-7262", "approved", "EMP-3054", "10 Apr 2026", "10 Apr 2027",
          kind="service"),
        c("MCL-7221", ["PRD-1709"], "The legacy valve fits older 15 mm installations without an adaptor.",
          ["without an adaptor"], None, "SRC-7255", "approved", "EMP-3028", "20 Jan 2026", "20 Jan 2027"),
        c("MCL-7222", [], "Tarnwell has made fittings in Meridia for 40 years.", ["for 40 years", "40 years of"],
          ("years making fittings", 40, "years"), "SRC-7263", "approved", "EMP-3470", "20 Jan 2026", "20 Jan 2027",
          kind="company"),
        c("MCL-7223", ["PRD-1704"], "The Tarnwell heavy wall bracket costs less than Selsmere Supports' heavy bracket on "
          "the same merchant's price list.", ["costs less than Selsmere"], None, "SRC-7264", "approved", "EMP-3470",
          "12 Nov 2026", "12 Feb 2027", kind="comparative", names_competitor="Selsmere Supports",
          legal=("EMP-3441", "16 Nov 2026")),
        c("MCL-7224", ["PRD-1705"], "Pipe support channel is made from 90% recycled steel.", ["90% recycled"],
          ("channel recycled steel", 90, "%"), "SRC-7259", "waiting for approval", kind="product", submitted="20 Nov 2026"),
    ]
    return {r["id"]: r for r in rows}


# ------------------------------------------------------------------ product messaging
MESSAGING = [
    ("PMS-1701", "PRD-1701", True, "Heating and plumbing installers fitting out new homes and flats.",
     "Soldered joints take time on site and need a hot works permit in occupied buildings.",
     [("Rated to 16 bar working pressure.", "MCL-7201"), ("Each joint is made in under 10 seconds with a standard press "
                                                          "tool.", "MCL-7202"),
      ("Made and tested to MSB 4410.", "MCL-7204")], ["press-fit elbow 22 mm", "press-fit elbow"]),
    ("PMS-1702", "PRD-1702", True, "Installers on commercial refits where pipework is changed with the building in use.",
     "A tee made with a flame needs a fire watch and a permit, and slows a refit floor by floor.",
     [("Tested to 1,000 pressure cycles.", "MCL-7203"), ("Each joint is made in under 10 seconds.", "MCL-7202"),
      ("Made and tested to MSB 4410.", "MCL-7204")], ["press-fit tee 22 mm", "press-fit tee"]),
    ("PMS-1703", "PRD-1703", True, "Facilities managers and maintenance contractors who look after plant rooms.",
     "A valve that does not shut off fully turns a small repair into a system drain-down.",
     [("Shuts off fully in a quarter turn.", "MCL-7205"), ("An expected service life of 25 years in a sealed heating "
                                                         "system.", "MCL-7206"),
      ("Rated to 20 bar.", "MCL-7207")], ["isolation valve 22 mm", "isolation valve"]),
    ("PMS-1704", "PRD-1704", True, "Mechanical contractors hanging heavy pipework and plant on masonry walls.",
     "Light brackets sag under filled pipework and have to be doubled up.",
     [("Holds 120 kg per fixing.", "MCL-7208"), ("Zinc plated for indoor and sheltered outdoor use.", "MCL-7209"),
      ("No red rust after a 500 hours salt spray test.", "MCL-7210")], ["heavy wall bracket"]),
    ("PMS-1705", "PRD-1705", True, "Building services contractors running pipe and cable on long straight routes.",
     "Supports made up on site from offcuts vary in strength and take time to fit.",
     [("Carries 250 kg per metre with supports 1 m apart.", "MCL-7211"), ("Cut to length on site with a standard "
                                                                          "hacksaw.", "MCL-7212"),
      ("From a company that has made fittings in Meridia for 40 years.", "MCL-7222")], ["pipe support channel 3 m",
                                                                                        "pipe support channel"]),
    ("PMS-1706", "PRD-1706", True, "Developers and housing providers who want a crew that arrives with a plan.",
     "Installation crews who start without a method statement cause rework and site delays.",
     [("Crews work to a written method statement on every site.", "MCL-7215"), ("Corve Valley Housing had twelve blocks "
                                                                                "fitted in 9 weeks.", "MCL-7216"),
      ("A company that has made fittings in Meridia for 40 years.", "MCL-7222")], ["installation"]),
    ("PMS-1707", "PRD-1707", True, "Owners of estates with several sites: schools, care homes, offices.",
     "Unplanned callouts cost more than visits planned in advance, and disrupt the people in the building.",
     [("Visits are booked at least 14 days ahead.", "MCL-7217"), ("Crews work to a written method statement.", "MCL-7215"),
      ("A company that has made fittings in Meridia for 40 years.", "MCL-7222")], ["planned maintenance"]),
    ("PMS-1708", "PRD-1708", True, "Contractors and owners handing over a new or refitted heating system.",
     "A system handed over without commissioning records holds up sign-off and the final payment.",
     [("Every visit ends with a signed commissioning certificate.", "MCL-7219"), ("A visit is offered within 5 days of the "
                                                                                  "request.", "MCL-7220"),
      ("A company that has made fittings in Meridia for 40 years.", "MCL-7222")], ["commissioning visit"]),
    ("PMS-1709", "PRD-1709", False, "Existing customers repairing older 15 mm installations.",
     "Older installations need a like-for-like valve where an adaptor will not fit.",
     [("Fits older 15 mm installations without an adaptor.", "MCL-7221"), ("Shuts off fully in a quarter turn.", "MCL-7205"),
      ("A company that has made fittings in Meridia for 40 years.", "MCL-7222")], ["legacy valve 15 mm", "legacy valve"]),
]


def messaging() -> dict:
    out = {}
    for mid, pid, promoted, audience, problem, proofs, names in MESSAGING:
        out[mid] = {"id": mid, "product_id": pid, "promoted": promoted, "audience": audience, "problem": problem,
                    "proof_points": [{"text": t, "claim_id": cid} for t, cid in proofs], "names_used": list(names),
                    "not_promoted_because": (None if promoted else "The product is discontinued and sold to existing "
                                                                   "customers only, from the price book's own list. "
                                                                   "Nothing is written to promote it.")}
    return out


def build_brand(today: date) -> dict:
    return {"mk_rules": brand_rules(),
            "mk_visual_identity": {cid: {"id": cid, "kind": "colour", "name": name, "hex": hx, "rgb": rgb, "use": use}
                                   for cid, name, hx, rgb, use in COLOURS},
            "mk_logo_files": {lid: {"id": lid, "file": f, "use": use, "smallest_size": small, "clear_space": space,
                                    "note": "Held as a file name and its rules only; the marketing system makes no image."}
                              for lid, f, use, small, space in LOGOS},
            "mk_channels": {cid: {"id": cid, "name": name, "limit": limit, "limit_unit": unit}
                            for cid, name, limit, unit in CHANNELS},
            "mk_brand_register": brand_register(today), "mk_sources": sources(today), "mk_claims": claims(today),
            "mk_product_messaging": messaging()}


def counts(d: dict) -> dict:
    return {"marketing claims waiting for approval": sum(1 for c in d.get("mk_claims", {}).values()
                                                         if c["status"] == "waiting for approval")}
