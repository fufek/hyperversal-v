import pytest

from hv5.research.cognitive_provider import ProviderContractError, run_provider_cycle


class FakeGenerator:
    def generate_hypotheses(self, observation, context):
        assert context["domain"] == "sat"
        return [{
            "id": "h1",
            "question": "Does an independent solver agree?",
            "claim": "The alternate solver agrees on frozen inputs.",
            "proposed_test": "Run a separately implemented solver.",
            "falsification_conditions": ["Any disagreement on identical inputs."],
            "evidence_refs": ["e1"],
            "limitations": ["One bounded case is not a general result."],
            "scores": {
                "knowledge_value": 0.9,
                "falsifiability": 1.0,
                "feasibility": 0.8,
                "resource_efficiency": 0.7,
            },
        }]


class FakeCritic:
    def critique_hypotheses(self, observation, hypotheses):
        return [{
            "hypothesis_id": "h1",
            "challenge": "Could both solvers share the same encoding defect?",
            "counterexamples": ["A separately validated encoding may expose disagreement."],
            "alternative_explanations": ["Both solvers may implement the same mistaken convention."],
            "missing_evidence": ["Independent validation of the canonical input encoding."],
        }]


def _request():
    return {
        "schema_version": "1.0",
        "cycle_id": "provider-cycle-1",
        "observation": {
            "id": "obs-1",
            "summary": "A bounded SAT result needs independent replication.",
            "evidence": [{"id": "e1", "sha256": "a" * 64}],
        },
        "context": {"domain": "sat", "prior_questions": ["Check encoding correctness"]},
    }


def test_host_injected_generator_and_separate_critic_run_a_cycle():
    report = run_provider_cycle(_request(), generator=FakeGenerator(), critic=FakeCritic())
    assert report["selected_hypothesis"]["hypothesis_id"] == "h1"
    assert report["provider_review"]["separate_instances"] is True
    assert report["provider_review"]["critiques"][0]["hypothesis_id"] == "h1"
    assert report["governance"]["executes_experiments"] is False
    assert report["cycle_digest_sha256"]


def test_same_provider_instance_cannot_generate_and_critique():
    provider = FakeGenerator()
    with pytest.raises(ProviderContractError, match="separate provider instances"):
        run_provider_cycle(_request(), generator=provider, critic=provider)


def test_missing_critic_output_is_rejected():
    class EmptyCritic:
        def critique_hypotheses(self, observation, hypotheses):
            return []

    with pytest.raises(ProviderContractError, match="exactly one critique"):
        run_provider_cycle(_request(), generator=FakeGenerator(), critic=EmptyCritic())


def test_unknown_critique_target_is_rejected():
    class WrongCritic:
        def critique_hypotheses(self, observation, hypotheses):
            return [{
                "hypothesis_id": "not-h1",
                "challenge": "Challenge",
                "counterexamples": [],
                "alternative_explanations": [],
                "missing_evidence": [],
            }]

    with pytest.raises(ProviderContractError, match="unknown hypothesis"):
        run_provider_cycle(_request(), generator=FakeGenerator(), critic=WrongCritic())


def test_generator_output_is_validated_by_core_orchestrator():
    class BadGenerator:
        def generate_hypotheses(self, observation, context):
            return [{"id": "broken"}]

    with pytest.raises(ValueError, match="missing required field"):
        run_provider_cycle(_request(), generator=BadGenerator(), critic=FakeCritic())


def test_generator_and_critic_receive_copies_not_mutable_request_objects():
    request = _request()
    before = repr(request)
    run_provider_cycle(request, generator=FakeGenerator(), critic=FakeCritic())
    assert repr(request) == before
