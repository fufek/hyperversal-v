import sys
import types
import pytest
from hv5.astronomy.noirlab import search_metadata

class FakeTable:
    colnames=["md5sum","instrument"]
    def __iter__(self):
        return iter([{"md5sum":"abc123","instrument":"DECam"}])

def test_noirlab_metadata_query(monkeypatch):
    class Client:
        @staticmethod
        def query_metadata(qspec,limit,cache):
            assert qspec["search"]==[["object","M31","contains"]]
            assert limit==5 and cache is False
            return FakeTable()
    monkeypatch.setitem(sys.modules,"astroquery",types.ModuleType("astroquery"))
    sub=types.ModuleType("astroquery.noirlab")
    sub.NOIRLab=Client
    monkeypatch.setitem(sys.modules,"astroquery.noirlab",sub)
    result=search_metadata("object","M31",limit=5)
    assert result["results"][0]["instrument"]=="DECam"

def test_noirlab_rejects_bad_field_or_limit():
    with pytest.raises(ValueError): search_metadata("object;drop","M31")
    with pytest.raises(ValueError): search_metadata("object","M31",limit=0)
