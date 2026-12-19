class DomainError(Exception):
    pass


class BusinessRuleError(DomainError):
    pass


class InvalidOrderStateError(DomainError):
    pass


class OrderItemNotFoundError(DomainError):
    pass
