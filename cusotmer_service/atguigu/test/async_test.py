"""
@Author  :86729
@Time    :2026/12/9
@Desc    :
"""
import asyncio
import selectors

from sqlalchemy import String, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from atguigu.common.event_loop import run_async
from atguigu.common.settings import get_settings

# 1. 创建异步引擎（async异步  sync同步）
engine =create_async_engine(url=get_settings().database_url,echo=True)

# 2. 创建异步session工厂
AsyncsSessionFactory = async_sessionmaker(engine,expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class User(Base):
    #映射user表/
    __tablename__ = "user"

    id:Mapped[int] = mapped_column(primary_key=True,autoincrement=True,nullable=False)
    name:Mapped[str] = mapped_column(String(20))

    #自定义对象的字符串表示形式，方便开发者查看对象内部的数据。
    def __repr__(self):
        return f"id: {self.id}, name: {self.name}"

async def select_demo():
    async with AsyncsSessionFactory() as session:
        print("1. 新增")
        user=User(name="张三")
        session.add(user)
        await session.commit()

        print("2. 查询")
        stmt = select(User)
        db_user =( await session.scalars(stmt)).all()
        print(f"查询结果: {db_user}")

async def compare_expire_on_commit():
    async with AsyncsSessionFactory() as session:
        user_tom = User(name="tom")
        session.add(user_tom)
        await session.commit()
        try:
            print(
                f"commit 后直接读取属性: user_tom.id = {user_tom.name}")
        except Exception as e:
            print(f"原因：commit 后属性已过期，异步环境禁止隐式发起同步查询！\n   报错详情: {e}")

async def main():
    # 初始化表
    # 同步方式：Base.metadata.create_all(engine) 结论：在异步连接下，不能直接通过Base.metadata.create_all(engine) 进行ddl的建表操作。

    # 异步连接   操作同步建表语句。能够桥接异步连接对同步语句的操作 ：连接对象手上.run_sync()
    # sqlalchemy 提供了一个桥接异步连接操作同步动作的方法：异步连接.run_sync(同步动作)

    async with engine.begin() as conn: #连接对象
        await conn.run_sync(Base.metadata.create_all)



    await select_demo()
    await compare_expire_on_commit()

    await engine.dispose()

if __name__ == '__main__':
    # asyncio.run(main())
    # asyncio.run(main(), loop_factory=lambda :asyncio.SelectorEventLoop(selectors.SelectSelector()))
    run_async(main())