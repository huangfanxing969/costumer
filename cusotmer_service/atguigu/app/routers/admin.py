"""
@Author  :86729
@Time    :2026/12/14
@Desc    :
"""
from typing import Any

from fastapi import APIRouter

from atguigu.app.depencies import StaffRoleDep, AdminServiceDep, AdminRoleDep
from atguigu.app.schemas import ReplyMessageRequest
from atguigu.app.services.admin import AdminService

router = APIRouter(prefix="/api/v1",tags=["管理员以及客服工作台对应的路由"])

@router.get("/handoffs",description="查询所以用户的有效工单列表")
async def get_handoffs_endpoint(
        admin_service:AdminServiceDep,
        _:StaffRoleDep,
):
    return await admin_service.get_handoff()

@router.get("/handoffs/{handoff_id}/messages",description="查询工单关联会话的全部消息")
async def get_handoff_messages_endpoint(handoff_id:str,
        admin_service:AdminServiceDep,
        _:StaffRoleDep
):
    return await admin_service.get_handoff_messages(handoff_id)
@router.post("/handoffs/{handoff_id}/accept",description="接单")
async def accept_handoff_endpoint(
        handoff_id:str,
        staff_role:StaffRoleDep,
        admin_service:AdminServiceDep,
):
    return await admin_service.accept_handoff(handoff_id, staff_role.user_id)
@router.post("/handoffs/{handoff_id}/messages",description="人工回复")
async def reply_messages_endpoint(
        handoff_id:str,
        _:StaffRoleDep,
        admin_service:AdminServiceDep,
        payload:ReplyMessageRequest
):

    return await admin_service.reply_messages(handoff_id, payload)

@router.post("/handoffs/{handoff_id}/resolve",description="结束服务")
async def resolve_reply_endpoint(
        handoff_id:str,
        staff_role:StaffRoleDep,
        admin_service:AdminServiceDep,
):
    return await admin_service.resolve_handoff(handoff_id, staff_role.user_id)

@router.get("/admin/metrics", description="查询运营指标")
async def get_metrics_endpoint(
        _:AdminRoleDep,
        admin_service:AdminServiceDep,
)->dict[str,Any]:
    return await admin_service.get_metrics()