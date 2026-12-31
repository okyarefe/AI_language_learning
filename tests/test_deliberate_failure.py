def test_deliberate_failure() -> None:
    raise AssertionError("temporary: proves that CI blocks the merge")
