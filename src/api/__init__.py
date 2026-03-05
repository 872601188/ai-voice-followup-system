"""
API路由模块
"""
from fastapi import APIRouter

from src.api.endpoints import tasks, customers, calls, templates, reports

router = APIRouter()

# 注册各模块路由
router.include_router(tasks.router, prefix="/tasks", tags=["任务管理"])
router.include_router(customers.router, prefix="/customers", tags=["客户管理"])
router.include_router(calls.router, prefix="/calls", tags=["通话管理"])
router.include_router(templates.router, prefix="/templates", tags=["话术模板"])
router.include_router(reports.router, prefix="/reports", tags=["报表统计"])
