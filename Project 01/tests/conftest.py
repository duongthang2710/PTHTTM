import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pytest
from diabetes_lab.settings import ROOT


@pytest.fixture(scope="session")
def full():
    import json

    return json.loads((ROOT / "examples/full.json").read_text())


@pytest.fixture(scope="session")
def engine():
    from diabetes_lab.agents.workflow import Coordinator

    return Coordinator("offline")
