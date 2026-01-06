class WeatherServiceError(Exception):
    """Базовое исключение сервиса погоды"""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(self.message)


class LocationNotFoundError(WeatherServiceError):
    """Локация не найдена"""

    pass


class LocationAlreadyExistsError(WeatherServiceError):
    """Локация уже существует"""

    pass


class WeatherObservationNotFoundError(WeatherServiceError):
    """Наблюдение за погодой не найдено"""

    pass


class ProviderError(WeatherServiceError):
    """Ошибка провайдера погоды"""

    pass


class ProviderUnavailableError(ProviderError):
    """Провайдер недоступен из-за circuit breaker"""

    pass


class ProviderTimeoutError(ProviderError):
    """Таймаут запроса к провайдеру"""

    pass


class ProviderResponseError(ProviderError):
    """Некорректный ответ от провайдера"""

    pass


class UnauthorizedError(WeatherServiceError):
    """Ошибка авторизации"""

    pass
