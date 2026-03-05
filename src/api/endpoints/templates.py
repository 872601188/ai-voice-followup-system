"""
话术模板API
"""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.models.models import Template
from src.models.schemas import TemplateCreate, TemplateResponse

router = APIRouter()


@router.get("", response_model=List[TemplateResponse])
async def list_templates(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """获取话术模板列表"""
    result = await db.execute(
        select(Template)
        .order_by(Template.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    templates = result.scalars().all()
    return templates


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取话术模板详情"""
    result = await db.execute(
        select(Template).where(Template.id == template_id)
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    return template


@router.post("", response_model=TemplateResponse)
async def create_template(
    template_data: TemplateCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建话术模板"""
    from uuid import uuid4
    from datetime import datetime
    
    template = Template(
        id=uuid4(),
        name=template_data.name,
        content=template_data.content,
        variables=template_data.variables,
        questions=template_data.questions,
        logic_rules=template_data.logic_rules,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    
    db.add(template)
    await db.commit()
    await db.refresh(template)
    
    return template


@router.put("/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: UUID,
    template_data: TemplateCreate,
    db: AsyncSession = Depends(get_db),
):
    """更新话术模板"""
    from datetime import datetime
    
    result = await db.execute(
        select(Template).where(Template.id == template_id)
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    template.name = template_data.name
    template.content = template_data.content
    template.variables = template_data.variables
    template.questions = template_data.questions
    template.logic_rules = template_data.logic_rules
    template.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(template)
    
    return template


@router.delete("/{template_id}")
async def delete_template(
    template_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """删除话术模板"""
    result = await db.execute(
        select(Template).where(Template.id == template_id)
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    # 检查是否有任务使用此模板
    from src.models.models import Task
    task_result = await db.execute(
        select(Task).where(Task.template_id == template_id).limit(1)
    )
    if task_result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="该模板正在被使用，无法删除")
    
    await db.delete(template)
    await db.commit()
    
    return {"message": "模板已删除"}


@router.post("/{template_id}/duplicate", response_model=TemplateResponse)
async def duplicate_template(
    template_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """复制话术模板"""
    from uuid import uuid4
    from datetime import datetime
    
    result = await db.execute(
        select(Template).where(Template.id == template_id)
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    new_template = Template(
        id=uuid4(),
        name=f"{template.name} (副本)",
        content=template.content,
        variables=template.variables,
        questions=template.questions,
        logic_rules=template.logic_rules,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    
    db.add(new_template)
    await db.commit()
    await db.refresh(new_template)
    
    return new_template
