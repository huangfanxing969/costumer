"""
@Author  :86729
@Time    :2026/12/9
@Desc    :
"""
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] /".env"

class Settings(BaseSettings):
    database_url:str = Field("localhost:5432",description="数据库地址配置信息")
    jwt_secret:str =Field("default-secret",description="jwt 加密使用的密钥")
    jwt_algorithm:str =Field("HS256",description="加密使用的算法")
    api_host:str =Field("localhost",description="服务访问的ip")
    api_port:int =Field(8000,description="服务访问的端口")
    cors_origins:list[str] = Field(["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174", "http://127.0.0.1:5174"],description="跨域的源")
    conversation_idle_timeout_minutes:int = Field(30,description="会话过期时间")
    message_merge_delay_ms:int = Field(800,description="消息的防抖时间窗口")


    internal_service_token: str = Field("customer-internal-token", description="服务内部访问令牌")
    ai_worker_poll_interval_ms: int = Field(100, description="Woker领取Turn时间")
    ai_timeout_seconds: int = Field(30, description="请求AI Service的http超时时间")
    ai_service_url: str = Field("http://127.0.0.1:8002", description="AI Service服务地址")
    ai_worker_max_attempts: int = Field(3, description="当前轮次重试AI Service调用次数")
    ai_worker_retry_delay_seconds: int = Field(2, description="重试延时")

    # 变量名一定要叫 model_config
    model_config = SettingsConfigDict(env_file=ENV_FILE,extra="ignore")


@lru_cache    # 缓存方法对象（地址）和方法返回值对象（地址）   {"func_address":"obj_address"} 带淘汰策略的缓存注解
def  get_settings()->Settings:
    return  Settings()

if __name__ == '__main__':

    settings = Settings()
    print(settings.database_url)
    print(settings.jwt_secret)
    print(settings.jwt_algorithm)