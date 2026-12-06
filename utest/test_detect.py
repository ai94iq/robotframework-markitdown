from io import BytesIO
from typing import Any

import pytest

from MarkItDownLibrary.detect import SelectiveSniffer


class RecordingDetector:
    def __init__(self) -> None:
        self.calls = 0

    def identify_stream(self, _stream: Any) -> str:
        self.calls += 1
        return "real"


@pytest.mark.parametrize("extension", [".pdf", ".PDF", ".docx", ".xlsx", ".pptx"])
def test_trusted_extension_skips_the_real_detector(extension: str) -> None:
    real = RecordingDetector()
    sniffer = SelectiveSniffer(real)
    with sniffer.trusting(extension):
        assert sniffer.identify_stream(BytesIO(b"x")).status == "skipped"
    assert real.calls == 0


@pytest.mark.parametrize("extension", [".txt", ".csv", ".html", "", ".pdfx"])
def test_other_extension_keeps_the_real_detector(extension: str) -> None:
    real = RecordingDetector()
    sniffer = SelectiveSniffer(real)
    with sniffer.trusting(extension):
        assert sniffer.identify_stream(BytesIO(b"x")) == "real"
    assert real.calls == 1


def test_real_detector_runs_again_after_the_block() -> None:
    real = RecordingDetector()
    sniffer = SelectiveSniffer(real)
    with sniffer.trusting(".pdf"):
        pass
    assert sniffer.identify_stream(BytesIO(b"x")) == "real"


def test_real_detector_runs_again_after_a_failure() -> None:
    sniffer = SelectiveSniffer(RecordingDetector())
    with pytest.raises(RuntimeError):
        with sniffer.trusting(".pdf"):
            raise RuntimeError("conversion failed")
    assert sniffer.identify_stream(BytesIO(b"x")) == "real"


def test_trust_is_isolated_between_threads() -> None:
    """A conversion on one thread does not switch off detection on another."""
    import threading

    real = RecordingDetector()
    sniffer = SelectiveSniffer(real)
    seen: list[str] = []
    with sniffer.trusting(".pdf"):
        thread = threading.Thread(target=lambda: seen.append(str(sniffer.identify_stream(BytesIO(b"x")))))
        thread.start()
        thread.join()
    assert seen == ["real"], "other thread must still use the real detector"


def test_nested_trust_restores_outer() -> None:
    sniffer = SelectiveSniffer(RecordingDetector())
    with sniffer.trusting(".pdf"):
        with sniffer.trusting(".txt"):
            assert sniffer.identify_stream(BytesIO(b"x")) == "real"
        assert sniffer.identify_stream(BytesIO(b"x")).status == "skipped"


def test_missing_detector_names_the_decision() -> None:
    from types import SimpleNamespace

    from MarkItDownLibrary.detect import install_sniffer

    with pytest.raises(RuntimeError, match="PLAN D7"):
        install_sniffer(SimpleNamespace())
