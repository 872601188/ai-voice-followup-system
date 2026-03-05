"""
通话管理API
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.models.models import Call, Dialog
from src.models.schemas import CallCreate, CallResponse, DialogDetail

router = APIRouter()


@router.get("", response_model=List[CallResponse])
async def list_calls(
    task_id: Optional[UUID] = Query(None, description="按任务ID筛选"),
    customer_id: Optional[UUID] = Query(None, description="按客户ID筛选"),
    status: Optional[str] = Query(None, description="按状态筛选"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """获取通话列表"""
    query = select(Call)
    
    if task_id:
        query = query.where(Call.task_id == task_id)
    if customer_id:
        query = query.where(Call.customer_id == customer_id)
    if status:
        query = query.where(Call.status == status)
    
    query = query.order_by(Call.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    calls = result.scalars().all()
    
    return calls


@router.get("/{call_id}", response_model=CallResponse)
async def get_call(
    call_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取通话详情"""
    result = await db.execute(
        select(Call).where(Call.id == call_id)
    )
    call = result.scalar_one_or_none()
    
    if not call:
        raise HTTPException(status_code=404, detail="通话记录不存在")
    
    return call


@router.get("/{call_id}/dialogs", response_model=List[DialogDetail])
async def get_call_dialogs(
    call_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取通话对话详情"""
    result = await db.execute(
        select(Dialog)
        .where(Dialog.call_id == call_id)
        .order_by(Dialog.sequence)
    )
    dialogs = result.scalars().all()
    
    return dialogs


@router.post("", response_model=CallResponse)
async def create_call(
    call_data: CallCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建通话记录（通常由系统自动创建）"""
    from uuid import uuid4
    from datetime import datetime
    
    # 验证任务和客户是否存在
    from src.models.models import Task, Customer
    
    task_result = await db.execute(
        select(Task).where(Task.id == call_data.task_id)
    )
    task = task_result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    customer_result = await db.execute(
        select(Customer).where(Customer.id == call_data.customer_id)
    )
    customer = customer_result.scalar_one_or_none()
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")
    
    call = Call(
        id=uuid4(),
        task_id=call_data.task_id,
        customer_id=call_data.customer_id,
        status="initiated",
        created_at=datetime.utcnow(),
    )
    
    db.add(call)
    
    # 更新客户状态
    customer.status = "calling"
    customer.call_count += 1
    customer.last_call_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(call)
    
    return call


@router.post("/{call_id}/end")
async def end_call(
    call_id: UUID,
    status: str = Query(..., description="结束状态: completed/failed/transferred"),
    duration: Optional[int] = Query(None, description="通话时长（秒）"),
    extracted_data: Optional[dict] = None,
    db: AsyncSession = Depends(get_db),
):
    """结束通话"""
    from datetime import datetime
    
    result = await db.execute(
        select(Call).where(Call.id == call_id)
    )
    call = result.scalar_one_or_none()
    
    if not call:
        raise HTTPException(status_code=404, detail="通话记录不存在")
    
    call.status = status
    call.duration = duration
    call.ended_at = datetime.utcnow()
    if extracted_data:
        call.extracted_data = extracted_data
    
    # 更新客户状态
    result = await db.execute(
        select(Customer).where(Customer.id == call.customer_id)
    )
    customer = result.scalar_one_or_none()
    if customer:
        if status == "completed":
            customer.status = "completed"
        elif status == "failed":
            customer.status = "failed"
        else:
            customer.status = status
    
    # 更新任务统计
    result = await db.execute(
        select(Task).where(Task.id == call.task_id)
    )
    task = result.scalar_one_or_none()
    if task:
        if status == "completed":
            task.completed_customers += 1
        else:
            task.failed_customers += 1
    
    await db.commit()
    await db.refresh(call)
    
    return call


@router.post("/{call_id}/transcription")
async def save_transcription(
    call_id: UUID,
    transcription: str,
    db: AsyncSession = Depends(get_db),
):
    """保存通话转写文本"""
    result = await db.execute(
        select(Call).where(Call.id == call_id)
    )
    call = result.scalar_one_or_none()
    
    if not call:
        raise HTTPException(status_code=404, detail="通话记录不存在")
    
    call.transcription = transcription
    await db.commit()
    await db.refresh(call)
    
    return {"message": "转写文本已保存"}


@router.post("/{call_id}/recording")
async def save_recording_url(
    call_id: UUID,
    recording_url: str,
    db: AsyncSession = Depends(get_db),
):
    """保存录音文件URL"""
    result = await db.execute(
        select(Call).where(Call.id == call_id)
    )
    call = result.scalar_one_or_none()
    
    if not call:
        raise HTTPException(status_code=404, detail="通话记录不存在")
    
    call.recording_url = recording_url
    await db.commit()
    await db.refresh(call)
    
    return {"message": "录音URL已保存"}
