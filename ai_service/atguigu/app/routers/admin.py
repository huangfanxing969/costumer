"""
@Author  :86729
@Time    :2026/12/23
@Desc    :
"""
from typing import Any

from fastapi import APIRouter, UploadFile
from starlette.responses import FileResponse

from atguigu.app.dependencies import AdminInfoRoleDep, AdminServiceDep


router = APIRouter(prefix="/api/v1",tags=["admin service 运行 路由"])



@router.post("/knowledge/upload")
async def upload_knowledge_endpoint(
    _:AdminInfoRoleDep,
    service:AdminServiceDep,
        file:UploadFile
)->dict[str, Any]:
    chunks = await service.upload_knowledge(file)
    return {"file_name":file.filename, "chunks":chunks}

@router.get("/knowledge")
async def search_knowledge_endpoint(
    _:AdminInfoRoleDep,
    service:AdminServiceDep,
)->list[dict[str, Any]]:
    return await service.search_knowledge()

@router.get("/admin/metrics")
async def get_metrics_endpoint(
    _:AdminInfoRoleDep,
    service:AdminServiceDep,
)->dict[str, Any]:
    return await service.get_metrics()
@router.get("/runs")
async def get_runs_endpoint(
    _:AdminInfoRoleDep,
    service:AdminServiceDep,
)->list[dict[str, Any]]:
    return await service.get_runs()

@router.get("/runs/{trace_id}")
async def get_runs_endpoint(
    trace_id:str,
    _:AdminInfoRoleDep,
    service:AdminServiceDep,
)->dict[str, Any]:
    return await service.get_run(trace_id)