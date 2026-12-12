import json

from agents import change_checker, classifier, log_reader
from memory.store import fingerprint


def test_mask_removes_secrets():
    s = log_reader.mask("key sk-live-abcdef123456 token tok_abc12345 mail a.b@x.com")
    assert "abcdef" not in s and "abc12345" not in s and "a.b@x.com" not in s


def test_log_reader_finds_signature_and_masks_keys():
    lines = [json.dumps({"ts": 1, "level": "ERROR", "path": "/checkout", "error_type": "TypeError",
                         "error": "bad operand", "api_key": "sk-live-secret123456", "request": {}})] * 3
    out = log_reader.read(lines, "/checkout", chunk_size=2)
    assert out["found"] and out["error_type"] == "TypeError" and out["count"] == 3
    assert out["chunks"] == 2 and out["secrets_masked"] == 3


def test_classifier_environment():
    assert classifier.classify({"error_type": "TimeoutError"}, {"suspect": None})["kind"] == "ENVIRONMENT"


def test_classifier_code_bug():
    r = classifier.classify({"error_type": "TypeError"}, {"suspect": {"id": "d1", "note": "x"}})
    assert r["kind"] == "CODE_BUG"


def test_change_checker_picks_latest_release_before_error():
    deploys = [{"id": "d1", "kind": "release", "time": 1, "note": "a", "files": {"a.py": {"before": "1\n", "after": "2\n"}}},
               {"id": "d2", "kind": "release", "time": 5, "note": "b", "files": {"a.py": {"before": "2\n", "after": "3\n"}}}]
    assert change_checker.check(deploys, 3)["suspect"]["id"] == "d1"


def test_fingerprint_ignores_numbers():
    assert fingerprint("KeyError", "/cart", "price 12") == fingerprint("KeyError", "/cart", "price 99")
