import json
import os
import re

PKG = os.path.join(os.path.dirname(__file__), "..", "zhuyinime")


def load():
    with open(os.path.join(PKG, "ime.json"), encoding="utf-8") as f:
        return json.load(f)


def test_required_fields():
    ime = load()
    for field in ("name", "guid", "locale", "icon", "moduleName", "serviceName"):
        assert ime.get(field), field


def test_guid_format():
    assert re.fullmatch(r"\{[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}\}", load()["guid"])


def test_module_and_class_exist():
    ime = load()
    src = open(os.path.join(PKG, ime["moduleName"] + ".py"), encoding="utf-8").read()
    assert f"class {ime['serviceName']}(" in src


def test_icon_is_valid_ico():
    with open(os.path.join(PKG, load()["icon"]), "rb") as f:
        assert f.read(4) == b"\x00\x00\x01\x00"
