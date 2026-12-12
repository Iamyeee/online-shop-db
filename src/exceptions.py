class ShopError(Exception):
    pass


class NotFoundError(ShopError):
    pass


class ValidationError(ShopError):
    pass


class InsufficientStockError(ShopError):
    pass


class InvalidStatusTransitionError(ShopError):
    pass


class ConcurrentUpdateError(ShopError):
    pass