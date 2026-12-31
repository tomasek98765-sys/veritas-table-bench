"""Grade two echo fixtures against a pinned, private case. No hosted provider or model."""
from pathlib import Path

from veritas.studio.contracts import CASE, read
from veritas.studio.promptfoo import assess


def get_assert(output, context):
    case = read(Path(__file__).resolve().with_name("case.json"), CASE)
    return assess(case, output)
