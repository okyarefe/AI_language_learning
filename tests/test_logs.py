import logging

from app.logs import show_logs


def test_info_messages_of_our_code_are_printed_once() -> None:
    show_logs()
    show_logs()

    assert logging.getLogger("app.generation.openai_generator").isEnabledFor(logging.INFO)
    assert len(logging.getLogger("app").handlers) == 1
