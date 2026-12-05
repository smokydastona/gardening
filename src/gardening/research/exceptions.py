class ResearchRequestError(RuntimeError):
    def __init__(self, provider: str, url: str, category: str, status: int | None = None):
        self.provider, self.url, self.category, self.status = provider, url, category, status
        super().__init__(f"{provider} {category} for {url}")


class CircuitOpenError(ResearchRequestError):
    def __init__(self, provider: str, url: str, remaining_seconds: float):
        self.remaining_seconds = remaining_seconds
        super().__init__(provider, url, "circuit_open")
        self.args = (f"{self.args[0]}; retry in {remaining_seconds:.1f} seconds",)
