from uuid import UUID


class EditorialAlertsError(Exception):
    """Exceção base do domínio."""


class ResourceNotFoundError(EditorialAlertsError):
    """Lançada quando uma matéria, atualização ou predição não existe."""


class InvalidDomainDataError(EditorialAlertsError):
    """Lançada quando os dados violam regras de negócio."""


class ModelEvaluationError(EditorialAlertsError):
    """Lançada após registrar no banco uma tentativa em que o modelo falhou."""

    def __init__(self, message: str, *, prediction_uuid: UUID) -> None:
        super().__init__(message)
        self.prediction_uuid = prediction_uuid