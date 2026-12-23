import json

import pytest

from hv5.voyager.archive import VoyagerArchive
from hv5.voyager.link import LinkConfig, LinkEmulator, packetize


def test_reference_profile_transfer_uses_virtual_time():
    result = LinkEmulator(LinkConfig(bandwidth_bps=160, one_way_delay_s=86400)).transfer(b"x" * 160)
    assert result.complete
    assert len(result.packets) == 1
    assert result.packets[0].transmit_end_s == pytest.approx(8.0)
    assert result.completed_at_s == pytest.approx(86408.0)


def test_packetization_and_fifo_transmission():
    assert list(packetize(b"abcdef", 2)) == [b"ab", b"cd", b"ef"]
    result = LinkEmulator(LinkConfig(bandwidth_bps=8, one_way_delay_s=10, max_payload_bytes=1)).transfer(b"abc")
    assert [p.transmit_end_s for p in result.packets] == [1, 2, 3]
    assert result.completed_at_s == 13


def test_outage_pushes_packet_transmission_past_window():
    config = LinkConfig(bandwidth_bps=8, one_way_delay_s=0, max_payload_bytes=1, outage_windows_s=((0.5, 2.0),))
    result = LinkEmulator(config).transfer(b"a")
    assert result.packets[0].transmit_start_s == 2.0
    assert result.packets[0].transmit_end_s == 3.0


def test_seeded_packet_loss_is_reproducible():
    config = LinkConfig(packet_loss_probability=0.5, seed=19, max_payload_bytes=1)
    first = LinkEmulator(config).transfer(b"abcdefgh")
    second = LinkEmulator(config).transfer(b"abcdefgh")
    assert [p.delivered for p in first.packets] == [p.delivered for p in second.packets]


def test_empty_transfer():
    result = LinkEmulator(LinkConfig()).transfer(b"")
    assert result.complete
    assert result.completed_at_s == 0


def test_archive_hash_chain_and_tamper_detection(tmp_path):
    path = tmp_path / "voyager.jsonl"
    archive = VoyagerArchive(path)
    archive.append({"kind": "test", "value": 1})
    archive.append({"kind": "test", "value": 2})
    assert archive.verify()["valid"] is True
    rows = path.read_text(encoding="utf-8").splitlines()
    changed = json.loads(rows[0])
    changed["event"]["value"] = 99
    rows[0] = json.dumps(changed)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    assert archive.verify()["valid"] is False
    with pytest.raises(ValueError):
        archive.append({"kind": "blocked"})
