"""Identify the fixed Tables-576 task from trusted local data without running a model."""

from __future__ import annotations

from pathlib import Path

from veritas.protocol import Study, digest, encoded
from veritas.study_plan import TABLES_PACKET, TABLES_REFERENCES
from .table_changes import draw
from .table_design import groups

ARCHIVE = Path(__file__).resolve().parents[1] / "examples" / "study" / "tables"
OUTPUTS = {
    "bayes": "34e1cfcac5c40e231269850dbcccc654394eaafccd0e420a9365dcb83084fa07",
    "tree": "5df00b1678c9ddc7ab4cea79093e2f5fc9f90ca14c5333358ae8f5e899f9c7ff",
}
INDEX = "b37cd532292c8b3e08f5833fa6ffb5b1f21421501a729422e75f2cbe003f5388"
DESIGN = "cbec78651b83098ebe7da6d34e24af15dddf0d8ec8d5d0838a239345e8668536"
PLAN = "6bb428e0de4c98f61b1f0befb8947b47e47beddcc4b93eb5112614d358d41251"


def prepare(folder: Path) -> tuple[Study, list[dict]]:
    seed = (ARCHIVE / "seed.txt").read_text(encoding="ascii").removesuffix("\n")
    study, families = draw(folder, seed)
    if (study.packet.sha256, study.references_sha256) != (TABLES_PACKET, TABLES_REFERENCES):
        raise ValueError("the regenerated Tables-576 data differ from the registered task")
    if (digest(encoded(families) + b"\n") != DESIGN
            or digest(encoded(groups(study, families)) + b"\n") != INDEX):
        raise ValueError("changed table families or six-version groups")
    return study, families
