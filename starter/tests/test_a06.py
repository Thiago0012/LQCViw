import sys

import pytest

from lqcviw.integrations.process import convert_checkpoint


def test_reject_wrong_input_before_converting(tmp_path):
    source = tmp_path / "other.txt"
    source.write_text("input")
    dest = tmp_path / "result.fchk"
    with pytest.raises(ValueError, match="chk"):
        convert_checkpoint(sys.executable, source, dest)
    assert not dest.exists()
