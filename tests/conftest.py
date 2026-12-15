import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "pid-generator"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

EXAMPLES = ROOT / "example outputs"
PRACTICES = SKILL / "references" / "practices"


def three_way_mixing():
    """TK-101 with FV-201 made a three-way valve whose bypass, line 2002, ends on the valve's third port
    instead of on a tee after it: the piping of a mixing valve, for the tests of port C."""
    from pidgen.model import PidModel, load

    d = load(EXAMPLES / "tk101" / "model.json").model_dump(by_alias=True, exclude_none=True)
    steam = next(ln for ln in d["lines"] if ln["seq"] == "2001")
    next(it for it in steam["items"] if it.get("tag") == "FV-201").update(type="three-way", id="FV-201")
    steam["items"] = [it for it in steam["items"] if it.get("id") != "FV-201-T2"]
    next(ln for ln in d["lines"] if ln["seq"] == "2002")["to"] = "tee:FV-201"
    return PidModel.model_validate(d)
