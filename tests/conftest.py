import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def statements(tmp_path_factory):
    """Fresh synthetic statements in a temporary folder (the generator is deterministic)."""
    import synthetic.generate as gen

    out = tmp_path_factory.mktemp("statements")
    gen.OUT = out
    gen.main()
    return out
