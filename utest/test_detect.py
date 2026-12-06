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
