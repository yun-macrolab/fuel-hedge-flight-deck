import json
import shutil

import pytest

from model.grid import build
from pipeline.sim_check import check_sim
from tests.test_grid import FAKE_PROV, SMALL_AXES


@pytest.fixture(scope="module")
def good(tmp_path_factory):
    from tests.conftest import make_fake_inputs
    d = tmp_path_factory.mktemp("sim")
    build("vtest", d, n_paths=300, seed=1, axes=SMALL_AXES, inputs=(make_fake_inputs(), FAKE_PROV))
    return d


def corrupt(good, tmp_path, fn):
    d = tmp_path / "v"; shutil.copytree(good, d)
    f = d / "v53-j0-p0.json"; obj = json.loads(f.read_text(encoding="utf-8")); fn(obj)
    f.write_text(json.dumps(obj), encoding="utf-8")
    return d


def test_good_version_passes(good):
    assert check_sim(good) == []


def test_broken_hist_sum(good, tmp_path):
    d = corrupt(good, tmp_path, lambda o: o["results"]["none"]["hist"].__setitem__(0, o["results"]["none"]["hist"][0] + 1))
    assert any("hist" in v for v in check_sim(d))


def test_missing_strategy(good, tmp_path):
    d = corrupt(good, tmp_path, lambda o: o["results"].pop("A-q1.0-a1.20-r0.0"))
    assert any("A-q1.0-a1.20-r0.0" in v for v in check_sim(d))


def test_percentiles_out_of_order(good, tmp_path):
    def bad(o):
        r = o["results"]["none"]; r["p95"] = r["p50"] - 1
    assert check_sim(corrupt(good, tmp_path, bad))


def test_missing_manifest(tmp_path):
    assert check_sim(tmp_path)
