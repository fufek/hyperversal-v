from hv5.astronomy.tap_client import parse_votable_tabledata, query_tap
import pytest
VOTABLE=b"""<VOTABLE xmlns="http://www.ivoa.net/xml/VOTable/v1.3"><RESOURCE><TABLE><FIELD name="obs_id"/><FIELD name="instrument"/><DATA><TABLEDATA><TR><TD>123</TD><TD>CAM</TD></TR></TABLEDATA></DATA></TABLE></RESOURCE></VOTABLE>"""
def test_parse_votable_tabledata():
    assert parse_votable_tabledata(VOTABLE)==[{"obs_id":"123","instrument":"CAM"}]
def test_query_tap_posts_adql_and_provenance():
    class Response:
        status=200
        def read(self): return VOTABLE
        def __enter__(self): return self
        def __exit__(self,*args): return False
    seen={}
    def opener(request,timeout):
        seen["body"]=request.data.decode()
        return Response()
    result=query_tap("https://archive.example/tap/sync","SELECT TOP 10 obs_id FROM ivoa.ObsCore",max_records=10,opener=opener)
    assert result["record_count"]==1 and result["results"][0]["obs_id"]=="123"
    assert result["response_sha256"] and "LANG=ADQL" in seen["body"]
@pytest.mark.parametrize("query",["DROP TABLE x","SELECT * FROM x; DELETE FROM y"])
def test_reject_unsafe_query(query):
    with pytest.raises(ValueError): query_tap("https://example/tap",query)
def test_reject_large_limit():
    with pytest.raises(ValueError): query_tap("https://example/tap","SELECT * FROM x",max_records=10001)
