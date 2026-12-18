"""
@Author  :86729
@Time    :2026/12/10
@Desc    :
"""
import asyncio
import selectors
from typing import Coroutine


def run_async(coro:Coroutine):

    asyncio.run(coro, loop_factory=lambda :asyncio.SelectorEventLoop(selectors.SelectSelector()))