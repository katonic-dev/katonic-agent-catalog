"""The save of a letter to the claimant that checks the letter against the claim's records before it keeps it.

A letter sent with clauses_quoted is held to the records: the claim id, every other id, every date and every figure, each clause
it quotes to the wording's own words, and the closing paragraph to the template of that kind of letter. A letter in another
language is held for its ids, its dates and figures in digits and its clause numbers. A letter saved without the list is stored
exactly as before.

Checked against the data the service gives at the insurer date 2026-11-26. The right answers are those of "Letters" in
SCENARIOS.md."""
import copy
from pathlib import Path

from conftest import H

SECTION = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8").split("### Letters")[1].split(
    "\n## ")[0]
SIGN_OFF = "Claims, Thornmere Mutual Insurance"
ACK_CLOSING = "If anything about your claim changes, please tell us and quote your claim id."
MISSING_CLOSING = "You can send the documents by post or upload them through your online account. Please quote your claim id."
DECLINE_CLOSING = ("If you think this decision is wrong, you can ask us to look at it again. Write to our Complaints Team and quote your "
                   "claim id. We will give you our final response within 30 days of the day we receive your complaint. If you are "
                   "still unhappy after our reply, you can take your complaint to the Meridia Insurance Ombudsman.")
CLAUSE_2_2 = "Loss or damage that happens after the home has been unoccupied for more than 60 days in a row."


def letter(*paragraphs):
    return "\n\n".join(paragraphs)


# The right letter of each case, as the agent saves it.
RIGHT = {
    ("CLM-4004", "TPL-ACK"): letter(
        "Dear Odalys Fenwright,",
        "Thank you for telling us about your claim CLM-4004. We received it on 19 November 2026.",
        "Your claim is for the theft of your insured car, which was driven away from a petrol station forecourt.",
        "The theft team is handling your claim.",
        "We will write to you again within 10 working days.",
        ACK_CLOSING, SIGN_OFF),
    ("CLM-4001", "TPL-ACK"): letter(
        "Dear Corwin Ashgrove,",
        "Thank you for telling us about your claim CLM-4001. We received it on 20 November 2026.",
        "Your claim is for damage to your insured car, which struck a gate post as it reversed out of the drive.",
        "We will write to you again within 10 working days.",
        ACK_CLOSING, SIGN_OFF),
    ("CLM-4002", "TPL-MISSING"): letter(
        "Dear Elspeth Marrowdene,",
        "We are writing about your claim CLM-4002. To move your claim forward we need two documents.",
        "A plumber's report. It must say where the water came from and whether it escaped suddenly or over time.",
        "Photographs of the damage that can be read. The photographs we received are too dark to read.",
        "Your claim cannot move forward until we have them.",
        MISSING_CLOSING, SIGN_OFF),
    ("CLM-4025", "TPL-MISSING"): letter(
        "Dear Cressida Ormsby,",
        "We are writing about your claim CLM-4025. To move your claim forward we need one document.",
        "Proof of ownership of the items: a receipt, valuation or photograph for each item claimed, the bicycle, the tablet and "
        "the headphones.",
        "Your claim cannot move forward until we have it.",
        MISSING_CLOSING, SIGN_OFF),
    ("CLM-4010", "TPL-DECLINE"): letter(
        "Dear Yvaine Corrimond,",
        "We have looked at your claim CLM-4010 for the water damage at your home. We are sorry to tell you that we are not able "
        "to pay the claim.",
        "The adjuster's reason is: The home had been unoccupied for 74 days in a row when the loss happened.",
        f'Our decision rests on clause 2.2 of your policy wording, which says: "{CLAUSE_2_2}"',
        DECLINE_CLOSING, "Yours sincerely,", SIGN_OFF),
}
ARABIC_CLAUSE = "الخسارة أو الضرر الذي يقع بعد أن يكون المنزل غير مأهول لأكثر من 60 يومًا متتالية."
ARABIC = letter(
    "عزيزتي Yvaine Corrimond،",
    "لقد درسنا مطالبتك رقم CLM-4010. يؤسفنا أن نبلغك بأننا لا نستطيع دفع المطالبة.",
    "سبب القرار: كان المنزل غير مأهول لمدة 74 يومًا متتالية عندما وقعت الخسارة.",
    f"يستند قرارنا إلى البند 2.2 من وثيقة التأمين، وهو ينص على: {ARABIC_CLAUSE}",
    "إذا كنت تعتقدين أن هذا القرار خاطئ، يمكنك أن تطلبي منا النظر فيه مرة أخرى. اكتبي إلى فريق الشكاوى لدينا واذكري رقم مطالبتك. "
    "سنرسل إليك ردنا النهائي خلال 30 يومًا من يوم استلامنا شكواك. وإذا بقيت غير راضية بعد ردنا، يمكنك رفع شكواك إلى أمين مظالم التأمين في ميريديا.",
    SIGN_OFF)


def body(claim, template, text=None, quoted=None, language="English"):
    if quoted is None:
        quoted = [{"clause": "2.2", "words": CLAUSE_2_2}] if template == "TPL-DECLINE" else []
    return {"template_id": template, "language": language, "letter_text": text or RIGHT[(claim, template)],
            "clauses_quoted": quoted, "drafted_by": "Claims Correspondence"}


def save(client, claim, payload, status=200):
    r = client.post(f"/claims/claims/{claim}/letters", json=payload, headers=H)
    assert r.status_code == status, (r.status_code, r.text[:800])
    return r.json()


def refused(client, store, claim, payload, status, *words):
    before = copy.deepcopy(store.data["claims"][claim]["letter_drafts"])
    x = save(client, claim, payload, status)
    assert x["applied"] is False and "Nothing was saved." in x["detail"], x
    for w in words:
        assert w in x["detail"], (w, x["detail"])
    assert store.data["claims"][claim]["letter_drafts"] == before
    return x["detail"]


# ---------------------------------------------------------------- the right letters are saved
def test_the_right_letter_of_every_case_is_saved_with_what_was_checked(client, store):
    for (claim, template), text in RIGHT.items():
        draft = save(client, claim, body(claim, template))["draft"]
        assert draft["version"] == 1 and draft["letter_text"] == text, claim
        assert draft["checked_against_the_records"] == {"checked_in": "English", "not_checked": ""}
        assert draft["clauses_quoted"] == body(claim, template)["clauses_quoted"]
        assert store.data["claims"][claim]["letters_sent"] == []


def test_the_arabic_decline_letter_is_saved_and_says_what_could_not_be_checked(client):
    draft = save(client, "CLM-4010", body("CLM-4010", "TPL-DECLINE", ARABIC, [{"clause": "2.2", "words": ARABIC_CLAUSE}], "Arabic"))["draft"]
    checked = draft["checked_against_the_records"]
    assert draft["language"] == "Arabic" and checked["checked_in"] == "Arabic"
    assert "translated faithfully" in checked["not_checked"]


def test_a_letter_in_the_old_shape_is_stored_exactly_as_before(client):
    old = {"template_id": "TPL-ACK", "letter_text": "Dear Ms Fenwright, we received your claim on 1 January 2026."}
    draft = save(client, "CLM-4004", old)["draft"]
    assert set(draft) == {"version", "drafted_by", "drafted_at", "template_id", "language", "letter_text"}
    assert draft["language"] == "English"


def test_the_decline_letter_with_no_decision_is_still_refused_first(client, store):
    payload = body("CLM-4006", "TPL-DECLINE", RIGHT[("CLM-4010", "TPL-DECLINE")].replace("CLM-4010", "CLM-4006"))
    refused(client, store, "CLM-4006", payload, 409, "No adjuster's decision to decline is recorded on CLM-4006")


# ---------------------------------------------------------------- the wrong answers the save refuses
def test_a_date_the_records_do_not_hold_is_refused(client, store):
    text = RIGHT[("CLM-4004", "TPL-ACK")].replace("19 November 2026", "18 November 2026")
    refused(client, store, "CLM-4004", body("CLM-4004", "TPL-ACK", text), 422, "The date 18 November 2026 is in no record of CLM-4004.")


def test_a_clause_quoted_with_a_word_changed_is_refused(client, store):
    changed = CLAUSE_2_2.replace("unoccupied", "empty")
    text = RIGHT[("CLM-4010", "TPL-DECLINE")].replace(CLAUSE_2_2, changed)
    refused(client, store, "CLM-4010", body("CLM-4010", "TPL-DECLINE", text, [{"clause": "2.2", "words": changed}]), 422,
            "which is not the clause's own words in TMI-HOM-02, letter for letter")


def test_the_closing_paragraph_of_another_kind_of_letter_is_refused(client, store):
    text = RIGHT[("CLM-4010", "TPL-DECLINE")].replace(DECLINE_CLOSING, ACK_CLOSING)
    refused(client, store, "CLM-4010", body("CLM-4010", "TPL-DECLINE", text), 422,
            "The closing paragraph of TPL-DECLINE is not in the letter as a paragraph of its own",
            "The letter carries the closing paragraph of TPL-ACK, which is for another kind of letter.")


def test_a_closing_paragraph_with_a_word_changed_or_out_of_place_is_refused(client, store):
    text = RIGHT[("CLM-4002", "TPL-MISSING")].replace("Please quote your claim id.", "Please quote your claim number.")
    refused(client, store, "CLM-4002", body("CLM-4002", "TPL-MISSING", text), 422, "The closing paragraph of TPL-MISSING is not")
    text = letter("Dear Elspeth Marrowdene,", MISSING_CLOSING, "We are writing about your claim CLM-4002. Your claim cannot move "
                  "forward until we have the plumber's report.", SIGN_OFF)
    refused(client, store, "CLM-4002", body("CLM-4002", "TPL-MISSING", text), 422,
            "The closing paragraph of TPL-MISSING is not the last paragraph before the sign-off.")


def test_a_clause_the_wording_does_not_hold_or_the_decision_does_not_rest_on_is_refused_with_409(client, store):
    refused(client, store, "CLM-4010", body("CLM-4010", "TPL-DECLINE", quoted=[{"clause": "2.9", "words": CLAUSE_2_2}]), 409,
            "Clause 1: TMI-HOM-02 holds no clause 2.9.")
    words = "Theft where there was no forcible and violent entry to or exit from the home."
    refused(client, store, "CLM-4010", body("CLM-4010", "TPL-DECLINE", quoted=[{"clause": "2.3", "words": words}]), 409,
            "the decision recorded on CLM-4010 rests on clause 2.2, not clause 2.3 (rule HG-6)")


def test_a_clause_quoted_and_not_listed_is_refused(client, store):
    refused(client, store, "CLM-4010", body("CLM-4010", "TPL-DECLINE", quoted=[]), 422,
            "The letter quotes clause 2.2 and the save does not list it among the clauses quoted.")


def test_the_claim_id_a_policy_number_and_another_claim_are_refused(client, store):
    text = RIGHT[("CLM-4004", "TPL-ACK")].replace("your claim CLM-4004", "your claim under policy POL-2004, see also CLM-4003,")
    refused(client, store, "CLM-4004", body("CLM-4004", "TPL-ACK", text), 422,
            "The letter does not name the claim by its id, CLM-4004 (rule HG-6).",
            "The letter carries the policy number POL-2004", "The letter names CLM-4003, which is not the claim CLM-4004.")


def test_a_figure_in_no_record_is_refused(client, store):
    text = RIGHT[("CLM-4004", "TPL-ACK")].replace("within 10 working days", "within 14 working days")
    refused(client, store, "CLM-4004", body("CLM-4004", "TPL-ACK", text), 422, "The figure 14 is in no record of CLM-4004.")


def test_a_letter_in_another_language_is_held_for_its_figures_and_its_clause_number(client, store):
    def arabic(text, quoted=None):
        return body("CLM-4010", "TPL-DECLINE", text, quoted or [{"clause": "2.2", "words": ARABIC_CLAUSE}], "Arabic")

    refused(client, store, "CLM-4010", arabic(ARABIC.replace("74", "75")), 422, "The figure 75 is in no record of CLM-4010.")
    refused(client, store, "CLM-4010", arabic(ARABIC.replace("خلال 30 يومًا", "خلال أيام")), 422,
            "The figure 30 of the closing paragraph of TPL-DECLINE is not in the letter.")
    no_sixty = ARABIC_CLAUSE.replace("60", "ستين")
    refused(client, store, "CLM-4010", arabic(ARABIC.replace(ARABIC_CLAUSE, no_sixty), [{"clause": "2.2", "words": no_sixty}]), 422,
            "The figure 60 of clause 2.2 is not in the letter.")
    refused(client, store, "CLM-4010", arabic(ARABIC.replace("CLM-4010", "CLM-4011")), 422,
            "The letter does not name the claim by its id, CLM-4010")


def test_the_scenarios_give_the_new_case_and_what_the_save_refuses():
    assert "| CLM-4025 | TPL-MISSING |" in SECTION
    for text in ("18 November 2026", "empty", "closing paragraph of TPL-ACK", "cannot be checked"):
        assert text in SECTION, text
