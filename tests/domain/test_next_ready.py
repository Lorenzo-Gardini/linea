from planner.domain.derived import next_ready
from tests.builders import node, project


def test_none_when_nothing_is_ready():
    assert next_ready(project()) is None
    assert next_ready(project(node("n1", completed=True))) is None


def test_first_step_of_the_line_wins_over_lower_ids_further_on():
    # n1 → n3 ; n2 → (nothing): n1 and n2 are both ready at depth 0; n1 has the lower id
    p = project(node("n2"), node("n1"), node("n3", deps=["n1"]))
    assert next_ready(p).id == "n1"
    p = project(node("n1", completed=True), node("n3", deps=["n1"]), node("n10", deps=["n1"]))
    assert next_ready(p).id == "n3"


def test_enters_a_ready_composite():
    p = project(
        node("n1", completed=True),
        node("n2", deps=["n1"]),
        node("n3", "n2", completed=True),
        node("n4", "n2", deps=["n3"]),
        node("n5", deps=["n2"]),
    )
    assert next_ready(p).id == "n4"


def test_waiting_activities_are_skipped():
    p = project(node("n1"), node("n2", deps=["n1"]))
    assert next_ready(p).id == "n1"
    p = project(node("n2", deps=["n1"]), node("n1", completed=True))
    assert next_ready(p).id == "n2"
