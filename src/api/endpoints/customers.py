"""
客户管理API
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.models.models import Customer
from src.models.schemas import CustomerCreate, CustomerResponse

router = APIRouter()


@router.get("", response_model=List[CustomerResponse])
async def list_customers(
    task_id: Optional[UUID] = Query(None, description="按任务ID筛选"),
    status: Optional[str] = Query(None, description="按状态筛选"),
    phone: Optional[str] = Query(None, description="按手机号搜索"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """获取客户列表"""
    query = select(Customer)
    
    if task_id:
        query = query.where(Customer.task_id == task_id)
    if status:
        query = query.where(Customer.status == status)
    if phone:
        query = query.where(Customer.phone.contains(phone))
    
    query = query.order_by(Customer.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    customers = result.scalars().all()
    
    return customers


@router.get("/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    customer_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取客户详情"""
    result = await db.execute(
        select(Customer).where(Customer.id == customer_id)
    )
    customer = result.scalar_one_or_none()
    
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")
    
    return customer


@router.post("", response_model=CustomerResponse)
async def create_customer(
    customer_data: CustomerCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建客户"""
    from uuid import uuid4
    from datetime import datetime
    
    # 验证任务是否存在
    from src.models.models import Task
    task_result = await db.execute(
        select(Task).where(Task.id == customer_data.task_id)
    )
    task = task_result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    customer = Customer(
        id=uuid4(),
        task_id=customer_data.task_id,
        name=customer_data.name,
        phone=customer_data.phone,
        business_no=customer_data.business_no,
        variables=customer_data.variables,
        status="pending",
        call_count=0,
        created_at=datetime.utcnow(),
    )
    
    db.add(customer)
    
    # 更新任务客户数
    task.total_customers += 1
    
    await db.commit()
    await db.refresh(customer)
    
    return customer


@router.put("/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: UUID,
    customer_data: CustomerCreate,
    db: AsyncSession = Depends(get_db),
):
    """更新客户信息"""
    result = await db.execute(
        select(Customer).where(Customer.id == customer_id)
    )
    customer = result.scalar_one_or_none()
    
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")
    
    customer.name = customer_data.name
    customer.phone = customer_data.phone
    customer.business_no = customer_data.business_no
    customer.variables = customer_data.variables
    
    await db.commit()
    await db.refresh(customer)
    
    return customer


@router.delete("/{customer_id}")
async def delete_customer(
    customer_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """删除客户"""
    result = await db.execute(
        select(Customer).where(Customer.id == customer_id)
    )
    customer = result.scalar_one_or_none()
    
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")
    
    # 更新任务客户数
    from src.models.models import Task
    task_result = await db.execute(
        select(Task).where(Task.id == customer.task_id)
    )
    task = task_result.scalar_one_or_none()
    if task:
        task.total_customers -= 1
    
    await db.delete(customer)
    await db.commit()
    
    return {"message": "客户已删除"}


@router.post("/{customer_id}/reset")
async def reset_customer(
    customer_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """重置客户状态（用于重新拨打）"""
    from datetime import datetime
    
    result = await db.execute(
        select(Customer).where(Customer.id == customer_id)
    )
    customer = result.scalar_one_or_none()
    
    if not customer:
        raise HTTPException(status_code=404, detail="客户不存在")
    
    customer.status = "pending"
    customer.call_count = 0
    customer.last_call_at = None
    
    await db.commit()
    await db.refresh(customer)
    
    return {"message": "客户状态已重置", "customer": customer}
