"""
@Author  :86729
@Time    :2026/12/14
@Desc    :
"""
import redis.asyncio as redis

redis_client=redis.Redis(host='192.168.100.128',port=6379,decode_responses=True)