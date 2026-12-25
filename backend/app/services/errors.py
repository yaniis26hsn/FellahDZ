"""Business/domain error hierarchy mapped to HTTP status codes by main.py."""


class DomainError(Exception):
    status_code: int = 400
    default_detail: str = "Requête invalide."

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.default_detail
        super().__init__(self.detail)


class BusinessValidationError(DomainError):
    status_code = 422
    default_detail = "Les données fournies sont invalides."


class AuthenticationError(DomainError):
    status_code = 401
    default_detail = "Authentification requise."


class ForbiddenError(DomainError):
    status_code = 403
    default_detail = "Accès interdit."


class NotFoundError(DomainError):
    status_code = 404
    default_detail = "Ressource introuvable."


class ConflictError(DomainError):
    status_code = 409
    default_detail = "Conflit de données."
