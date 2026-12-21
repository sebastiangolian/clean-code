from domain.shared import ConflictError, NotFoundError


class InvalidOrderStateError(ConflictError):
    pass


class OrderItemNotFoundError(NotFoundError):
    pass
