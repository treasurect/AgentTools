class TokenManager:
    _token = None
    _user_id = None

    @classmethod
    def set_token(cls, token:str):
        cls._token = token

    @classmethod
    def get_token(cls):
        return cls._token

    @classmethod
    def set_user_id(cls, user_id: int):
        cls._user_id = user_id

    @classmethod
    def get_user_id(cls):
        return cls._user_id

    @classmethod
    def clear_token(cls):
        cls._token = None
        cls._user_id = None
