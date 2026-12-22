from agent.agent import decide_if_clarification_needed

def test_vague_request_requires_clarification():
    assert decide_if_clarification_needed("something nice").action == "clarify"

def test_specific_request_can_continue():
    assert decide_if_clarification_needed("Find vegetarian dosa in Bengaluru").action == "continue"
