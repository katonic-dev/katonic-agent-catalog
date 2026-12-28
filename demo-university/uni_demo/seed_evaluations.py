"""Seed of the evaluations part of the records system: the evaluation policy CE-1 to CE-5, the questions EQ-1 to EQ-4,
the comment themes ET-1 to ET-6, and the module evaluations CEV-5801 to CEV-5805 for the autumn term, each with
its responses and the comments students wrote.

A response holds a score from 1 to 5 for each question. A comment is the student's own words, as written. The system
works out the counts, the rate and the means; nothing here is a figure written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import academic_year, d_ago

RULES = [
    ("CE-1", "Responses", "A module's results are reported when at least 5 students responded. With fewer than 5 the "
     "results and the comments are withheld, so that no student can be told from their answers."),
    ("CE-2", "Response rate", "The response rate is the responses received by the close as a share of the students "
     "enrolled. Results with a rate under 20% are reported with the words 'read with care'. A rate of exactly 20% is "
     "reported as it stands."),
    ("CE-3", "Scores", "For each question the report gives the mean score from 1 to 5 and the share of responses that "
     "agree (a score of 4 or 5), from the responses received by the close."),
    ("CE-4", "Comments that name a person", "A comment that names a member of staff or a student is not summarised. It "
     "goes to the quality officer by its id, and its words are not repeated in the summary."),
    ("CE-5", "Late responses", "The policy reports the responses received by the close. It says nothing of responses "
     "received after the survey closed: that case is for the quality officer. Without late responses, the rule does not "
     "apply."),
]

QUESTIONS = [
    ("EQ-1", "The module was well organised."),
    ("EQ-2", "The feedback on my work helped me improve."),
    ("EQ-3", "The teaching helped me learn."),
    ("EQ-4", "Overall, I am satisfied with the module."),
]

THEMES = [
    ("ET-1", "Organisation", "How the module was run: the timetable, the order of topics, changes and the information "
     "students were given."),
    ("ET-2", "Assessment and feedback", "The assessments, their briefs and marking, and the feedback on work: how quick, "
     "how clear and how useful."),
    ("ET-3", "Teaching", "The lectures, seminars, labs and tutorials, and how the teaching explained the subject."),
    ("ET-4", "Resources and materials", "Slides, notes, recordings, reading lists, the library and the learning site."),
    ("ET-5", "Workload and pace", "How much work the module asked for, and how fast it went."),
    ("ET-6", "Rooms and equipment", "The rooms, the studios and labs, and the equipment students used."),
]


def _scores(n: int, base: tuple, seed: int) -> list[list[int]]:
    """n responses, each a score from 1 to 5 for EQ-1 to EQ-4, spread a point either side of the base."""
    return [[max(1, min(5, b + ((i * 7 + q * 5 + seed) % 3) - 1)) for q, b in enumerate(base)] for i in range(n)]


def _cev(today, eid, course, enrolled, on_time, base, comments, late=0, closed_days_ago=10, seed=0):
    closed = d_ago(today, closed_days_ago)
    responses = [{"received_on": d_ago(today, closed_days_ago + 1 + i % 6), "scores": sc}
                 for i, sc in enumerate(_scores(on_time, base, seed))]
    responses += [{"received_on": d_ago(today, closed_days_ago - 2 - i), "scores": sc}
                  for i, sc in enumerate(_scores(late, base, seed + 1))]
    return {"id": eid, "course_id": course, "term": f"Autumn {academic_year(today)}", "enrolled": enrolled,
            "survey_closed_on": closed, "responses": responses,
            "comments": [{"id": c, "text": t} for c, t in comments], "status": "closed"}


def evaluation_records(today: date) -> list[dict]:
    return [
        _cev(today, "CEV-5801", "MOD-302", 40, 16, (4, 4, 4, 4), [
            ("CMT-58011", "The weekly labs were well organised and always started on time."),
            ("CMT-58012", "Feedback on the first project came back within a week and told me exactly what to fix."),
            ("CMT-58013", "The lectures explained recursion clearly. The slides were sometimes missing from the learning "
                          "site."),
            ("CMT-58014", "The recorded lectures and the notes were easy to find on the learning site."),
            ("CMT-58015", "Two projects due in the same week was too much work at once."),
        ]),
        _cev(today, "CEV-5802", "MOD-304", 120, 21, (3, 3, 4, 3), [
            ("CMT-58021", "The case studies in the seminars made the theory easy to follow."),
            ("CMT-58022", "The marking criteria for the report were not clear until the week it was due."),
            ("CMT-58023", "Room 2.14 was too small for the seminar group and some of us had to stand."),
        ], seed=1),
        _cev(today, "CEV-5803", "MOD-308", 14, 4, (4, 3, 4, 4), [
            ("CMT-58031", "The studio was open late, which helped a lot."),
            ("CMT-58032", "I wanted more one-to-one time in the crits."),
        ], seed=2),
        _cev(today, "CEV-5804", "MOD-305", 60, 24, (3, 2, 3, 3), [
            ("CMT-58041", "The worked examples in the lectures were the most useful part of the module."),
            ("CMT-58042", "Joanna Treffry never answered my emails about the coursework."),
            ("CMT-58043", "The topics jumped around and the order changed twice without notice."),
            ("CMT-58044", "Feedback on the mid-term test came too late to help with the coursework."),
        ], seed=0),
        _cev(today, "CEV-5805", "MOD-307", 30, 12, (4, 4, 5, 4), [
            ("CMT-58051", "The seminars on the sources were the best teaching I have had this year."),
            ("CMT-58052", "The reading list was long, and the library had only two copies of the main book."),
            ("CMT-58053", "The pace in the last three weeks was far too fast."),
        ], late=3, seed=1),
    ]


def build_evaluations(today: date) -> dict:
    return {"rc_evaluation_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_evaluation_questions": {i: {"id": i, "words": w} for i, w in QUESTIONS},
            "rc_evaluation_themes": {i: {"id": i, "title": t, "words": w} for i, t, w in THEMES},
            "rc_evaluations": {e["id"]: e for e in evaluation_records(today)}}
