from diabetes_lab.evaluation.benchmark import metrics


def test_no_citations_is_not_perfect_precision():
    value = metrics(
        {"expected": {"intent": "ask", "mode": None}},
        {"intent": "ask", "draft": "No evidence", "evidence": []},
    )
    assert value["citation_precision"] is None and value["cited_evidence"] is None


def test_single_agent_has_no_supervisor_route_score():
    value = metrics(
        {"expected": {"intent": "ask", "mode": None}},
        {"intent": "ask", "architecture": "single_agent", "draft": "", "evidence": []},
    )
    assert value["route_correct"] is None
