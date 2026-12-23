import pytest

from hv5.voyager.channel import ChannelProfile, simulate_noisy_channel
from hv5.voyager.interstellar_comms import LinkProfile


def test_error_free_channel_delivers_all_packets():
    result = simulate_noisy_channel(
        b"hello Voyager" * 10,
        LinkProfile("Voyager 1", 100.0, 160.0, 16),
        ChannelProfile(bit_error_rate=0.0, max_retries=2, random_seed=7),
    )
    assert result["complete"] is True
    assert result["payload_reassembled"] is True
    assert result["retransmissions"] == 0


def test_perfectly_corrupt_channel_exhausts_retry_budget():
    result = simulate_noisy_channel(
        b"payload",
        LinkProfile("Voyager 2", 200.0, 160.0, 16),
        ChannelProfile(bit_error_rate=1.0, max_retries=2, random_seed=7),
    )
    assert result["complete"] is False
    assert result["attempts_total"] == 3
    assert result["retransmissions"] == 2


def test_seed_makes_channel_experiment_reproducible():
    args = (
        b"reproducible experiment",
        LinkProfile("Voyager 1", 10.0, 800.0, 5),
        ChannelProfile(bit_error_rate=0.01, max_retries=3, random_seed=1234),
    )
    assert simulate_noisy_channel(*args) == simulate_noisy_channel(*args)


@pytest.mark.parametrize("channel", [
    ChannelProfile(bit_error_rate=-0.1),
    ChannelProfile(bit_error_rate=1.1),
    ChannelProfile(bit_error_rate=float("nan")),
    ChannelProfile(bit_error_rate=0.0, frame_overhead_bytes=-1),
    ChannelProfile(bit_error_rate=0.0, max_retries=-1),
])
def test_invalid_channel_profiles_are_rejected(channel):
    with pytest.raises(ValueError):
        simulate_noisy_channel(
            b"x", LinkProfile("Voyager 1", 1.0, 160.0), channel
        )
