import asyncio

import pytest

from app.core.circuit_breaker import CircuitBreaker, CircuitBreakerConfig, CircuitState
from app.core.errors import ProviderUnavailableError


@pytest.fixture
def circuit_breaker():
    """Создает circuit breaker с тестовой конфигурацией"""
    config = CircuitBreakerConfig(failure_threshold=3, reset_timeout=1)
    return CircuitBreaker(config)


@pytest.mark.asyncio
async def test_circuit_breaker_initial_state(circuit_breaker):
    """Проверяет начальное состояние circuit breaker"""
    assert circuit_breaker.state == CircuitState.CLOSED
    assert circuit_breaker.failure_count == 0


@pytest.mark.asyncio
async def test_circuit_breaker_successful_call(circuit_breaker):
    """Проверяет успешный вызов через circuit breaker"""
    async def success_func():
        return "success"

    result = await circuit_breaker.call(success_func)
    assert result == "success"
    assert circuit_breaker.state == CircuitState.CLOSED
    assert circuit_breaker.failure_count == 0


@pytest.mark.asyncio
async def test_circuit_breaker_opens_after_threshold(circuit_breaker):
    """Проверяет размыкание circuit breaker после превышения порога ошибок"""
    async def failing_func():
        raise RuntimeError("Test error")

    for i in range(3):
        with pytest.raises(RuntimeError):
            await circuit_breaker.call(failing_func)

        if i < 2:
            assert circuit_breaker.state == CircuitState.CLOSED
        else:
            assert circuit_breaker.state == CircuitState.OPEN

    assert circuit_breaker.failure_count == 3


@pytest.mark.asyncio
async def test_circuit_breaker_rejects_when_open(circuit_breaker):
    """Проверяет отклонение запросов когда circuit breaker разомкнут"""
    async def failing_func():
        raise RuntimeError("Test error")

    for _ in range(3):
        with pytest.raises(RuntimeError):
            await circuit_breaker.call(failing_func)

    assert circuit_breaker.state == CircuitState.OPEN

    async def any_func():
        return "should not execute"

    with pytest.raises(ProviderUnavailableError) as exc_info:
        await circuit_breaker.call(any_func)

    assert "Circuit breaker is open" in str(exc_info.value)


@pytest.mark.asyncio
async def test_circuit_breaker_transitions_to_half_open(circuit_breaker):
    """Проверяет переход в состояние half-open после таймаута"""
    async def failing_func():
        raise RuntimeError("Test error")

    for _ in range(3):
        with pytest.raises(RuntimeError):
            await circuit_breaker.call(failing_func)

    assert circuit_breaker.state == CircuitState.OPEN

    await asyncio.sleep(1.1)

    async def success_func():
        return "success"

    result = await circuit_breaker.call(success_func)
    assert result == "success"
    assert circuit_breaker.state == CircuitState.CLOSED
    assert circuit_breaker.failure_count == 0


@pytest.mark.asyncio
async def test_circuit_breaker_resets_on_success_in_half_open(circuit_breaker):
    """Проверяет закрытие circuit breaker при успехе в half-open состоянии"""
    async def failing_func():
        raise RuntimeError("Test error")

    for _ in range(3):
        with pytest.raises(RuntimeError):
            await circuit_breaker.call(failing_func)

    assert circuit_breaker.state == CircuitState.OPEN

    await asyncio.sleep(1.1)

    async def success_func():
        return "recovered"

    result = await circuit_breaker.call(success_func)
    assert result == "recovered"
    assert circuit_breaker.state == CircuitState.CLOSED


@pytest.mark.asyncio
async def test_circuit_breaker_reopens_on_failure_in_half_open(circuit_breaker):
    """Проверяет повторное размыкание при ошибке в half-open"""
    async def failing_func():
        raise RuntimeError("Test error")

    for _ in range(3):
        with pytest.raises(RuntimeError):
            await circuit_breaker.call(failing_func)

    assert circuit_breaker.state == CircuitState.OPEN

    await asyncio.sleep(1.1)

    with pytest.raises(RuntimeError):
        await circuit_breaker.call(failing_func)

    assert circuit_breaker.state == CircuitState.OPEN


@pytest.mark.asyncio
async def test_circuit_breaker_reset(circuit_breaker):
    """Проверяет ручной сброс circuit breaker"""
    async def failing_func():
        raise RuntimeError("Test error")

    for _ in range(3):
        with pytest.raises(RuntimeError):
            await circuit_breaker.call(failing_func)

    assert circuit_breaker.state == CircuitState.OPEN
    assert circuit_breaker.failure_count == 3

    circuit_breaker.reset()

    assert circuit_breaker.state == CircuitState.CLOSED
    assert circuit_breaker.failure_count == 0
