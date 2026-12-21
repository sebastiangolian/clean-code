from domain.shared import ConflictError


class AlreadyExistsError(ConflictError):
    pass
