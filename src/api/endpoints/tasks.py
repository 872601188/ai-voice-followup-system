"""
任务管理API
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.models.schemas import (
    TaskCreate, TaskUpdate, TaskResponse, 
    TaskStart, CustomerImportResponse
)
from src.services.task_service import TaskService

router = APIRouter()


@router.post("", response_model=TaskResponse)
async def create_task(
    task: TaskCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建回访任务"""
    service = TaskService(db)
    return await service.create_task(task)


@router.get("", response_model=List[TaskResponse])
async def list_tasks(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """获取任务列表"""
    service = TaskService(db)
    return await service.list_tasks(skip=skip, limit=limit, status=status)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """获取任务详情"""
    service = TaskService(db)
    task = await service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: UUID,
    task_update: TaskUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新任务"""
    service = TaskService(db)
    return await service.update_task(task_id, task_update)


@router.delete("/{task_id}")
async def delete_task(
    task_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """删除任务"""
    service = TaskService(db)
    await service.delete_task(task_id)
    return {"message": "任务已删除"}


@router.post("/{task_id}/customers/import", response_model=CustomerImportResponse)
async def import_customers(
    task_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """批量导入客户"""
    service = TaskService(db)
    return await service.import_customers(task_id, file)


@router.post("/{task_id}/start")
async def start_task(
    task_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """启动任务"""
    service = TaskService(db)
    return await service.start_task(task_id)


@router.post("/{task_id}/pause")
async def pause_task(
    task_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """暂停任务"""
    service = TaskService(db)
    return await service.pause_task(task_id)


@router.post("/{task_id}/stop")
async def stop_task(
    task_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """停止任务"""
    service = TaskService(db)
    return await service.stop_task(task_id)


@router.get("/{task_id}/stats")
async def get_task_stats(
    task_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """获取任务统计"""
    service = TaskService(db)
    return await service.get_task_stats(task_id)
