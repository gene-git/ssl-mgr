from .exception import DNSException


class Cache:
    pass


class Resolver:
    def __init__(self, configure=True):
        self.nameservers = []
        self.port = 53
        self.cache = None

    def resolve(self, query, rr_type):
        raise DNSException('no dns in tests')
