"""
@Author  :86729
@Time    :2026/12/11
@Desc    :
"""

import uuid
from datetime import datetime,  UTC


def get_utcnow() -> datetime:
    return datetime.now(tz=UTC)


def get_uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"

def normalize_resource_id(resource_id:str)->str:
    """
       职责：清晰业务ID(订单ID/商品ID) 能够在发送请求调用电商服务接口的时候，根据ID找对
       只对被调用方支持的格式，在调用方侧清洗(后续可以做很多清洗)
       :param resource_id:
       :return:

       """
    return resource_id.strip().upper().replace("-", "_")