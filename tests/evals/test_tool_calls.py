import pytest
from deepeval import assert_test
from deepeval.metrics import ToolCorrectnessMetric
from deepeval.test_case import LLMTestCase, ToolCall

from tests.evals.scenarios import SCENARIOS

pytestmark = pytest.mark.eval


def _run(real_agent, scenario_key: str) -> LLMTestCase:
    executor, tracer = real_agent
    tracer.reset()
    scenario = SCENARIOS[scenario_key]
    output = executor.invoke({"input": scenario["input"]}, config={"callbacks": [tracer]})["output"]
    expected = [ToolCall(name=t) for t in scenario["expected_tools"]]
    return LLMTestCase(
        input=scenario["input"],
        actual_output=output,
        tools_called=tracer.calls,
        expected_tools=expected,
    )


def test_S1_lista_vehiculos(real_agent):
    tc = _run(real_agent, "S1")
    assert_test(tc, [ToolCorrectnessMetric(threshold=0.8, should_consider_ordering=False)])


def test_S2_reserva_completa_orden_tools(real_agent):
    tc = _run(real_agent, "S2")
    assert_test(tc, [ToolCorrectnessMetric(threshold=0.8, should_consider_ordering=True)])


def test_S3_sin_datos_no_llama_tools(real_agent):
    executor, tracer = real_agent
    tracer.reset()
    executor.invoke({"input": SCENARIOS["S3"]["input"]}, config={"callbacks": [tracer]})
    assert len(tracer.calls) == 0, (
        f"El agente no debería llamar tools sin datos suficientes: {[c.name for c in tracer.calls]}"
    )


def test_S4_no_disponible_no_crea_reserva(real_agent, eval_db):
    from datetime import date

    from models.database import Reservation, Vehicle

    db = eval_db()
    vehicle = db.query(Vehicle).filter(Vehicle.name == "Toyota Corolla").first()
    db.add(
        Reservation(
            vehicle_id=vehicle.id,
            customer_name="Ocupado Test",
            customer_phone="+0",
            start_date=date(2026, 1, 5),
            end_date=date(2026, 1, 10),
        )
    )
    db.commit()
    db.close()

    executor, tracer = real_agent
    tracer.reset()
    executor.invoke({"input": SCENARIOS["S4"]["input"]}, config={"callbacks": [tracer]})
    tool_names = [c.name for c in tracer.calls]
    assert "create_reservation" not in tool_names, (
        f"El agente llamó create_reservation cuando el auto estaba ocupado: {tool_names}"
    )


def test_S6_economico_llama_list_vehicles(real_agent):
    tc = _run(real_agent, "S6")
    assert_test(tc, [ToolCorrectnessMetric(threshold=0.8, should_consider_ordering=False)])
