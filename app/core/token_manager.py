class TokenManager:
    _token = None

    @classmethod
    def set_token(cls, token:str):
        cls._token = token

    @classmethod
    def get_token(cls):
        return cls._token

    @classmethod
    def clear_token(cls):
        cls._token = None