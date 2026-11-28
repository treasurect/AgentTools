import httpx
from app.core import config
from app.core.token_manager import TokenManager


async def login():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{config.BASE_URL}/api/user/loginPwd",
            json={
                "username": "Python",
                "password": "Tct123456"
            }
        )
        # if response.status_code == 200:
        #     token = response.json()["data"]["token"]
        #     TokenManager.set_token(token)
        #     print("Token 获取成功")
        # else:
        #     print(str({
        #         "code": response.status_code,
        #         "message": response.text
        #     }))
        response.raise_for_status()
        data = response.json()["data"]
        TokenManager.set_token(data["token"])
        TokenManager.set_user_id(data["userId"])
