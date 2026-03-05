"""
任务服务 - 任务CRUD、客户导入、任务控制
"""
import csv
import io
import uuid
from datetime import datetime
from typing import List, Optional

import pandas as pd
from fastapi import UploadFile
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.models import Customer, Task, Template
from src.models.schemas import (
    CustomerImportResponse,
    TaskCreate,
    TaskResponse,
    TaskStats,
    TaskUpdate,
)


class TaskService:
    """任务服务类"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(self, task_data: TaskCreate) -> Task:
        """创建回访任务"""
        # 验证模板是否存在
        template_result = await self.db.execute(
            select(Template).where(Template.id == task_data.template_id)
        )
        template = template_result.scalar_one_or_none()
        if not template:
            raise ValueError(f"模板不存在: {task_data.template_id}")

        # 创建任务
        task = Task(
            id=uuid.uuid4(),
            name=task_data.name,
            template_id=task_data.template_id,
            status="created",
            schedule_config=task_data.schedule_config.model_dump(),
            total_customers=0,
            completed_customers=0,
            failed_customers=0,
        )

        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)

        return task

    async def list_tasks(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
    ) -> List[Task]:
        """获取任务列表"""
        query = select(Task)
        
        if status:
            query = query.where(Task.status == status)
        
        query = query.order_by(Task.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_task(self, task_id: uuid.UUID) -> Optional[Task]:
        """获取任务详情"""
        result = await self.db.execute(
            select(Task).where(Task.id == task_id)
        )
        return result.scalar_one_or_none()

    async def update_task(
        self,
        task_id: uuid.UUID,
        task_update: TaskUpdate,
    ) -> Task:
        """更新任务"""
        task = await self.get_task(task_id)
        if not task:
            raise ValueError(f"任务不存在: {task_id}")

        # 只能更新created状态的任务
        if task.status != "created":
            raise ValueError(f"只能更新created状态的任务，当前状态: {task.status}")

        update_data = {}
        if task_update.name is not None:
            update_data["name"] = task_update.name
        if task_update.schedule_config is not None:
            update_data["schedule_config"] = task_update.schedule_config.model_dump()

        if update_data:
            update_data["updated_at"] = datetime.utcnow()
            await self.db.execute(
                update(Task).where(Task.id == task_id).values(**update_data)
            )
            await self.db.commit()
            await self.db.refresh(task)

        return task

    async def delete_task(self, task_id: uuid.UUID) -> None:
        """删除任务"""
        task = await self.get_task(task_id)
        if not task:
            raise ValueError(f"任务不存在: {task_id}")

        # 只能删除created或completed状态的任务
        if task.status not in ["created", "completed", "failed"]:
            raise ValueError(f"无法删除运行中的任务，当前状态: {task.status}")

        await self.db.delete(task)
        await self.db.commit()

    async def import_customers(
        self,
        task_id: uuid.UUID,
        file: UploadFile,
    ) -> CustomerImportResponse:
        """批量导入客户"""
        task = await self.get_task(task_id)
        if not task:
            raise ValueError(f"任务不存在: {task_id}")

        # 读取文件内容
        content = await file.read()
        
        # 根据文件扩展名选择解析方式
        filename = file.filename or ""
        
        try:
            if filename.endswith('.csv'):
                df = pd.read_csv(io.BytesIO(content))
            elif filename.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(io.BytesIO(content))
            else:
                raise ValueError("不支持的文件格式，请使用CSV或Excel文件")
        except Exception as e:
            raise ValueError(f"文件解析失败: {str(e)}")

        # 验证必要列
        required_columns = ['name', 'phone']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(f"缺少必要列: {missing_columns}")

        # 导入客户
        total = len(df)
        success = 0
        failed = 0
        errors = []

        for idx, row in df.iterrows():
            try:
                # 验证手机号格式
                phone = str(row['phone']).strip()
                if not phone or len(phone) < 7:
                    raise ValueError("手机号格式不正确")

                # 收集变量字段
                variables = {}
                for col in df.columns:
                    if col not in ['name', 'phone']:
                        variables[col] = str(row[col]) if pd.notna(row[col]) else ""

                customer = Customer(
                    id=uuid.uuid4(),
                    task_id=task_id,
                    name=str(row['name']).strip(),
                    phone=phone,
                    business_no=str(row.get('business_no', '')).strip() if pd.notna(row.get('business_no')) else None,
                    variables=variables,
                    status="pending",
                    call_count=0,
                )

                self.db.add(customer)
                success += 1

            except Exception as e:
                failed += 1
                errors.append({
                    "row": idx + 2,  # Excel行号从1开始，还有表头
                    "name": row.get('name', ''),
                    "phone": row.get('phone', ''),
                    "error": str(e),
                })

        # 更新任务客户数
        if success > 0:
            task.total_customers += success
            await self.db.commit()

        return CustomerImportResponse(
            total=total,
            success=success,
            failed=failed,
            errors=errors,
        )

    async def start_task(self, task_id: uuid.UUID) -> Task:
        """启动任务"""
        task = await self.get_task(task_id)
        if not task:
            raise ValueError(f"任务不存在: {task_id}")

        if task.status not in ["created", "paused"]:
            raise ValueError(f"无法启动任务，当前状态: {task.status}")

        if task.total_customers == 0:
            raise ValueError("任务中没有客户，请先导入客户")

        task.status = "running"
        task.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(task)

        # TODO: 触发Celery异步任务
        # from src.tasks import start_outbound_calls.delay
        # start_outbound_calls.delay(str(task_id))

        return task

    async def pause_task(self, task_id: uuid.UUID) -> Task:
        """暂停任务"""
        task = await self.get_task(task_id)
        if not task:
            raise ValueError(f"任务不存在: {task_id}")

        if task.status != "running":
            raise ValueError(f"无法暂停任务，当前状态: {task.status}")

        task.status = "paused"
        task.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(task)

        return task

    async def stop_task(self, task_id: uuid.UUID) -> Task:
        """停止任务"""
        task = await self.get_task(task_id)
        if not task:
            raise ValueError(f"任务不存在: {task_id}")

        if task.status not in ["running", "paused"]:
            raise ValueError(f"无法停止任务，当前状态: {task.status}")

        task.status = "completed"
        task.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(task)

        return task

    async def get_task_stats(self, task_id: uuid.UUID) -> TaskStats:
        """获取任务统计"""
        task = await self.get_task(task_id)
        if not task:
            raise ValueError(f"任务不存在: {task_id}")

        # 查询各状态客户数
        from sqlalchemy import func
        
        result = await self.db.execute(
            select(
                Customer.status,
                func.count(Customer.id).label('count')
            )
            .where(Customer.task_id == task_id)
            .group_by(Customer.status)
        )
        
        status_counts = {row.status: row.count for row in result.all()}
        
        total = task.total_customers
        completed = status_counts.get('completed', 0)
        failed = status_counts.get('failed', 0) + status_counts.get('no_answer', 0) + status_counts.get('busy', 0)
        pending = total - completed - failed

        # 计算完成率
        completion_rate = (completed / total * 100) if total > 0 else 0

        # 计算平均通话时长
        from src.models.models import Call
        
        avg_duration_result = await self.db.execute(
            select(func.avg(Call.duration))
            .where(Call.task_id == task_id)
            .where(Call.status == "completed")
        )
        avg_duration = avg_duration_result.scalar() or 0

        return TaskStats(
            task_id=task_id,
            total_customers=total,
            completed=completed,
            failed=failed,
            pending=pending,
            completion_rate=round(completion_rate, 2),
            avg_duration=round(avg_duration, 2) if avg_duration else None,
        )
