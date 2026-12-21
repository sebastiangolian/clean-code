class DomainError(Exception):
    pass


class BusinessRuleError(DomainError):
    pass


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    pass


class ConcurrentChangeError(ConflictError):
    pass
