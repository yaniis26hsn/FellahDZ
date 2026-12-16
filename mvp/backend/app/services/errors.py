class DomainError(Exception):
    """Erreur métier convertie en réponse HTTP par le handler global."""

    status_code = 400

    def __init__(self, detail: str):
        self.detail = detail
        super().__init__(detail)


class NotFoundError(DomainError):
    status_code = 404


class ForbiddenError(DomainError):
    status_code = 403


class ConflictError(DomainError):
    status_code = 409


class BusinessValidationError(DomainError):
    status_code = 422
