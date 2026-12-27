"""Prod deliverable checks (a13): privacy firewall flag read from the saved package, and no VBA."""
import base64
import importlib.util
import struct
import sys
import zipfile
from pathlib import Path

GEN = Path(__file__).resolve().parents[1] / "src" / "forge_lite.py"


def load():
    spec = importlib.util.spec_from_file_location("g", str(GEN))
    g = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["x"]
    try:
        spec.loader.exec_module(g)
    except SystemExit:
        pass
    finally:
        sys.argv = argv
    return g


def fake_book(path, firewall, vba):
    pkg = b"PK-fake-package"
    perm = f"<PermissionList><CanEvaluateFuturePackages>false</CanEvaluateFuturePackages><FirewallEnabled>{firewall}</FirewallEnabled></PermissionList>".encode()
    blob = struct.pack("<ii", 0, len(pkg)) + pkg + struct.pack("<i", len(perm)) + perm + struct.pack("<i", 0)
    xml = ('<?xml version="1.0" encoding="utf-16"?><DataMashup xmlns="http://schemas.microsoft.com/DataMashup">'
           + base64.b64encode(blob).decode() + "</DataMashup>").encode("utf-16")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("customXml/item1.xml", xml)
        z.writestr("xl/connections.xml", "<connections/>")
        if vba:
            z.writestr("xl/vbaProject.bin", b"x")


def test_firewall_flag_read_from_package(tmp_path):
    g = load()
    on, off = tmp_path / "on.xlsx", tmp_path / "off.xlsx"
    fake_book(on, "true", False)
    fake_book(off, "false", False)
    assert g.datamashup_firewall_enabled(on) is True
    assert g.datamashup_firewall_enabled(off) is False


def test_release_package_rules(tmp_path):
    g = load()
    good, macro, privacy_off = tmp_path / "g.xlsx", tmp_path / "m.xlsx", tmp_path / "p.xlsx"
    fake_book(good, "true", False)
    fake_book(macro, "true", True)
    fake_book(privacy_off, "false", False)
    assert g.release_package_check(good)["ok"] is True
    assert g.release_package_check(macro)["ok"] is False
    assert g.release_package_check(privacy_off)["ok"] is False
    assert g.release_package_check(tmp_path / "missing.xlsx")["ok"] is False
