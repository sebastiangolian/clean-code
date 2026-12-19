from domain.shared import DomainError


class InvalidOrderStateError(DomainError):
    pass


class OrderItemNotFoundError(DomainError):
    pass
