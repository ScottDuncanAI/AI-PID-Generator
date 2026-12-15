import pytest

from pidgen.model import Line
from pidgen.profile import Profile, format_size, parse_size


@pytest.mark.parametrize("size, text", [(0.25, "1/4"), (0.5, "1/2"), (0.75, "3/4"), (1, "1"),
                                        (1.5, "1-1/2"), (2.5, "2-1/2"), (3, "3"), (24, "24")])
def test_size_round_trip(size, text):
    assert format_size(size) == text
    assert parse_size(text) == size


@pytest.fixture(scope="module")
def prof():
    return Profile.load("isa-ansi-d")


@pytest.mark.parametrize("code", ["SW", "DHS", "DHR"])
def test_seawater_and_district_heating_have_service_codes(prof, code):
    # A seawater cooler or a district heating substation could not be drawn without LIN-01 errors.
    assert code in prof.services


def _line(**kw):
    base = dict(seq="1001", size=3, service="PL", spec="B1A", fluid="X", to="a:b")
    base.update(kw)
    return Line.model_validate({"from": "c:d", **base})


@pytest.mark.parametrize("kw, text", [
    ({}, '3"-PL-1001-B1A'),
    ({"insulation": "IH"}, '3"-PL-1001-B1A-IH'),
    ({"size": 1.5, "service": "LS", "seq": "2001", "spec": "S1A", "insulation": "IP"}, '1-1/2"-LS-2001-S1A-IP'),
])
def test_line_number_round_trip(prof, kw, text):
    ln = _line(**kw)
    assert prof.line_number(ln) == text
    d = prof.parse_line_number(text)
    assert d["size"] == ln.size and d["service"] == ln.service and d["seq"] == ln.seq
    assert d["spec"] == ln.spec and d["insulation"] == ln.insulation


def test_unparseable_line_number(prof):
    assert prof.parse_line_number("three inch process line") is None


def test_policy_helpers(prof):
    assert prof.spec_class("A6A") == 600
    assert prof.spec_class("nope") is None
    assert prof.policy["cv_station"] == "full"
