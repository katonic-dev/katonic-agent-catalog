"""An answer a workflow builder sends as Python writes an object is measured as the JSON text is.

A builder may read the answer's JSON text as an object before it sends it, and send the object as Python writes it:
single quotes, True, False and None. Found on a first build on a cluster. This file is written by hand; the generator
does not write it."""
import json

import pytest

from conftest import H
from test_workflow_steps_ai_agent_run_quality_review import CASES, RIGHT, review, review_path


@pytest.mark.parametrize("ident", CASES)
def test_an_answer_sent_as_python_writes_an_object_is_measured_the_same(client, ident):
    as_json = json.dumps({"picks": RIGHT[ident]})
    as_python = str(json.loads(as_json))
    assert as_python != as_json and "'picks'" in as_python
    assert review(client, ident, as_python) == review(client, ident, as_json)


def test_text_that_is_neither_json_nor_a_literal_object_is_still_refused(client):
    for sent in ("__import__('os').getcwd()", "{'picks': open}", "['picks']", "picks"):
        got = client.get(review_path(CASES[0]), params={"answer": sent}, headers=H)
        assert got.status_code == 422, (sent, got.text)
