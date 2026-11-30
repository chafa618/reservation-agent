import pytest
from deepeval import assert_test
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams

from tests.evals.scenarios import SCENARIOS

pytestmark = pytest.mark.eval


def _make_geval(scenario_key: str) -> GEval:
    s = SCENARIOS[scenario_key]
    return GEval(
        name=f"response_quality_{scenario_key}",
        criteria=s["response_criteria"],
        evaluation_steps=s["response_steps"],
        evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
        threshold=s.get("_threshold", 0.7),
    )


def _run(real_agent, scenario_key: str) -> LLMTestCase:
    executor, tracer = real_agent
    tracer.reset()
    scenario = SCENARIOS[scenario_key]
    output = executor.invoke({"input": scenario["input"]}, config={"callbacks": [tracer]})["output"]
    return LLMTestCase(input=scenario["input"], actual_output=output)


def test_S1_respuesta_lista_precios(real_agent):
    tc = _run(real_agent, "S1")
    assert_test(tc, [_make_geval("S1")])


def test_S2_respuesta_confirma_reserva(real_agent):
    tc = _run(real_agent, "S2")
    assert_test(tc, [_make_geval("S2")])


def test_S3_respuesta_pide_datos(real_agent):
    tc = _run(real_agent, "S3")
    assert_test(tc, [_make_geval("S3")])


def test_S5_respuesta_precio_sin_inventar(real_agent):
    tc = _run(real_agent, "S5")
    assert_test(tc, [_make_geval("S5")])
