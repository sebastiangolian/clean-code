class DomainError(Exception):
    pass


class BusinessRuleError(DomainError):
    pass


class ConcurrentChangeError(DomainError):
    pass
