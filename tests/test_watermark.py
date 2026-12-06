"""Tests for the watermark logic. Run with: python tests/test_watermark.py"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from main import _newer


def test_watermark_never_moves_into_the_future():
    future = datetime.now(timezone.utc) + timedelta(days=9)
    assert _newer(None, future) <= datetime.now(timezone.utc)


def test_keeps_the_latest_timestamp():
    older = datetime(2026, 1, 1, tzinfo=timezone.utc)
    newer = datetime(2026, 2, 1, tzinfo=timezone.utc)
    assert _newer(older, newer) == newer
    assert _newer(newer, older) == newer


def test_handles_missing_values():
    ts = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert _newer(ts, None) == ts
    assert _newer(None, None) is None


if __name__ == "__main__":
    tests = [f for name, f in sorted(globals().items()) if name.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)} tests passed")
