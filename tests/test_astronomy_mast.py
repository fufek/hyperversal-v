import json
import pytest
from hv5.astronomy.mast import search_cone

def test_mast_cone_search_records_query_and_response_hash():
    class Response:
        status=200
        def read(self): return b'{"status":"COMPLETE","data":[{"obsid":123}]}'
        def __enter__(self): return self
        def __exit__(self,*args): return False
    seen={}
    def opener(request,timeout):
        seen["body"]=request.data.decode()
        return Response()
    result=search_cone(10.0,-20.0,0.3,opener=opener)
    assert result["record_count"]==1
    assert result["results"][0]["obsid"]==123
    assert result["response_sha256"]
    assert json.loads(__import__("urllib.parse").parse.parse_qs(seen["body"])["request"][0])["service"]=="Mast.Caom.Cone"

@pytest.mark.parametrize("ra,dec,radius",[(360,0,1),(1,91,1),(1,0,0)])
def test_mast_rejects_invalid_coordinates(ra,dec,radius):
    with pytest.raises(ValueError): search_cone(ra,dec,radius)
