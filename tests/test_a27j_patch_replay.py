"""Exact anchor replay, LF/CRLF checkouts, refusal without partial writes."""
import importlib.util
import subprocess
import sys
from pathlib import Path
import pytest
from test_a27k1_early_exit import recover_previous

ROOT=Path(__file__).resolve().parents[1]
PATCH=ROOT/"tools/patches/a27j_prodfix.py"
spec=importlib.util.spec_from_file_location("a27j",PATCH)
P=importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

def recover():
    recovered={}
    for name,(before,after,anchors) in P.PATCHES.items():
        final=(ROOT/name).read_text(encoding="utf-8")
        final = recover_previous(name, final)
        # Reverse the A27K patch before proving exact historical A27J replay.
        later_path = ROOT / "tools/patches/a27k_inspector.py"
        later_spec = importlib.util.spec_from_file_location("a27k_later", later_path)
        later = importlib.util.module_from_spec(later_spec)
        later_spec.loader.exec_module(later)
        if name in later.PATCHES:
            lb, la, lm = later.PATCHES[name]
            assert later.digest(final) == la
            for old, new in reversed(lm):
                assert final.count(new) == 1
                final = final.replace(new, old, 1)
            assert later.digest(final) == lb
        assert P.digest(final)==after
        cur=final
        for old,new in reversed(anchors):
            assert cur.count(new)==1
            cur=cur.replace(new,old,1)
        assert P.digest(cur)==before
        recovered[name]=(cur,final)
    return recovered

@pytest.mark.parametrize("newline",["\n","\r\n"])
def test_replay_exact_and_refuses_second(tmp_path,newline):
    for name,(base,final) in recover().items():
        path=tmp_path/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(base,encoding="utf-8",newline=newline)
    def run():return subprocess.run([sys.executable,str(PATCH),str(tmp_path)],capture_output=True,text=True,timeout=30)
    result=run()
    assert result.returncode==0,result.stderr
    for name,(_,final) in recover().items():
        assert (tmp_path/name).read_bytes()==final.encode("utf-8")
    result=run()
    assert result.returncode!=0 and "already applied" in result.stderr
    for name,(_,final) in recover().items():
        assert (tmp_path/name).read_bytes()==final.encode("utf-8")

def test_tampered_second_file_refuses_without_writes(tmp_path):
    paths={}
    for name,(base,_) in recover().items():
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(base+("tampered" if name.startswith("docs") else ""),encoding="utf-8")
        paths[path]=path.read_bytes()
    result=subprocess.run([sys.executable,str(PATCH),str(tmp_path)],capture_output=True,text=True,timeout=30)
    assert result.returncode!=0 and "base hash differs" in result.stderr
    assert all(p.read_bytes()==value for p,value in paths.items())
