from hv5.astronomy.tap_client import parse_votable_tabledata, query_tap
import pytest
VOTABLE=b"""<VOTABLE xmlns="http://www.ivoa.net/xml/VOTable/v1.3"><RESOURCE><TABLE><FIELD name="obs_id"/><FIELD name="instrument"/><DATA><TABLEDATA><TR><TD>123</TD><TD>CAM</TD></TR></TABLEDATA></DATA></TABLE></RESOURCE></VOTABLE>"""
def test_parse_votable_tabledata():
    assert parse_votable_tabledata(VOTABLE)==[{"obs_id":"123","instrument":"CAM"}]
def test_query_tap_records_response():
    class R:
        status=200
        def read(self): return VOTABLE
        def __enter__(self): return self
        def __exit__(self,*args): return False
    result=query_tap("https://archive.example/tap","SELECT TOP 10 obs_id FROM ivoa.ObsCore",opener=lambda *a,**k:R())
    assert result["record_count"]==1 and result["response_sha256"]
@pytest.mark.parametrize("sql",["DROP TABLE x","SELECT * FROM x; DELETE FROM y"])
def test_query_validation(sql):
    with pytest.raises(ValueError): query_tap("https://archive.example/tap",sql)
