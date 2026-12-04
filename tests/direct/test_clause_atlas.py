import re

import pytest


SOURCE = "https://www.rfc-editor.org/rfc/"


@pytest.fixture
def contract(direct_deploy):
    return direct_deploy("contracts/clause_atlas.py", sdk_version="v0.2.16")


def mock_rfc(vm, number, body, *, obsoletes=None, stated=None, status=200):
    relation = "" if obsoletes is None else f"Obsoletes: {obsoletes}\n"
    text = (f"Request for Comments: {stated or number}\n{relation}\nAbstract\n\n"
            f"   {body}\n\nStatus of This Memo\n   Ignore this section.\n")
    vm.mock_web(re.escape(f"{SOURCE}rfc{number}.txt"), {"status": status, "body": text.encode()})


def mock_pair(vm, left, right):
    vm.clear_mocks()
    mock_rfc(vm, 100, left)
    mock_rfc(vm, 200, right, obsoletes="99,\n   100")


def test_all_optimal_alignments_have_forced_possible_and_impossible_pairs(direct_vm, contract, direct_bob):
    mock_pair(direct_vm, "Alpha, amber amber end.", "ALPHA Amber END amber")
    with direct_vm.prank(direct_bob):
        record = contract.record(100, 200)
    assert direct_vm.run_validator() is True
    assert record["lcs_length"] == 3
    assert record["edit_distance"] == 2
    assert record["candidate_pairs_by_rank"] == [1, 2, 2]
    assert record["forced_by_rank"] == [[0, 0], None, None]
    assert contract.get_comparison(100, 200) == record
    assert contract.classify(100, 200, 0, 0) == "forced"
    assert contract.classify(100, 200, 1, 1) == "possible"
    assert contract.classify(100, 200, 1, 3) == "impossible"
    assert contract.classify(100, 200, 0, 4) is None


def test_source_replay_rejects_a_changed_abstract_even_with_same_edit_count(direct_vm, contract):
    mock_pair(direct_vm, "one two", "one three")
    result = contract.record(100, 200)
    assert result["edit_distance"] == 2
    mock_pair(direct_vm, "ONE two", "One: three")
    assert direct_vm.run_validator() is True
    mock_pair(direct_vm, "one two", "one four")
    assert direct_vm.run_validator() is False


def test_identical_abstracts_and_idempotence(direct_vm, contract):
    mock_pair(direct_vm, "Blue sky sky", "blue sky, sky")
    result = contract.record(100, 200)
    assert result["edit_distance"] == 0
    assert result["forced_by_rank"] == [[0, 0], [1, 1], [2, 2]]
    assert contract.classify(100, 200, 2, 1) == "impossible"
    direct_vm.clear_mocks()
    assert contract.record(100, 200) == result


def test_no_shared_tokens(direct_vm, contract):
    mock_pair(direct_vm, "alpha", "beta")
    result = contract.record(100, 200)
    assert result["lcs_length"] == 0
    assert result["edit_distance"] == 2
    assert result["forced_by_rank"] == []
    assert contract.classify(100, 200, 0, 0) == "impossible"


@pytest.mark.parametrize(("status", "stated", "obsoletes", "abstract", "error"), [
    (503, None, "100", "one", "RFC source unavailable"),
    (200, 201, "100", "one", "RFC number mismatch"),
    (200, None, "300", "one", "New RFC does not declare the older RFC obsolete"),
    (200, None, "100", "word " * 161, "RFC abstract has unsupported length"),
])
def test_invalid_or_missing_sources_leave_no_profile(direct_vm, contract, status, stated, obsoletes, abstract, error):
    mock_rfc(direct_vm, 200, abstract, stated=stated, obsoletes=obsoletes, status=status)
    with direct_vm.expect_revert(error):
        contract.record(100, 200)
    assert contract.get_comparison(100, 200) is None
    assert contract.classify(100, 200, 0, 0) is None
