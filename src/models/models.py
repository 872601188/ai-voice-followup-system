"""
数据库模型定义
"""
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base


class Task(Base):
    """回访任务表"""
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    template_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("templates.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="created")
    
    # 外呼策略配置
    schedule_config: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    
    # 统计字段
    total_customers: Mapped[int] = mapped_column(Integer, default=0)
    completed_customers: Mapped[int] = mapped_column(Integer, default=0)
    failed_customers: Mapped[int] = mapped_column(Integer, default=0)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    template: Mapped["Template"] = relationship("Template", back_populates="tasks")
    customers: Mapped[list["Customer"]] = relationship("Customer", back_populates="task", cascade="all, delete-orphan")
    calls: Mapped[list["Call"]] = relationship("Call", back_populates="task", cascade="all, delete-orphan")


class Customer(Base):
    """客户表"""
    __tablename__ = "customers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    business_no: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    variables: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    
    # 回访状态
    status: Mapped[str] = mapped_column(String(20), default="pending")
    call_count: Mapped[int] = mapped_column(Integer, default=0)
    last_call_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # 关系
    task: Mapped["Task"] = relationship("Task", back_populates="customers")
    calls: Mapped[list["Call"]] = relationship("Call", back_populates="customer", cascade="all, delete-orphan")


class Template(Base):
    """话术模板表"""
    __tablename__ = "templates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    variables: Mapped[list[str]] = mapped_column(JSON, default=list)
    questions: Mapped[list[Dict[str, Any]]] = mapped_column(JSON, default=list)
    logic_rules: Mapped[list[Dict[str, Any]]] = mapped_column(JSON, default=list)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    tasks: Mapped[list["Task"]] = relationship("Task", back_populates="template")


class Call(Base):
    """通话记录表"""
    __tablename__ = "calls"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    
    # 通话状态
    status: Mapped[str] = mapped_column(String(20), default="initiated")
    duration: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 秒
    recording_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    transcription: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extracted_data: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # 关系
    task: Mapped["Task"] = relationship("Task", back_populates="calls")
    customer: Mapped["Customer"] = relationship("Customer", back_populates="calls")
    dialogs: Mapped[list["Dialog"]] = relationship("Dialog", back_populates="call", cascade="all, delete-orphan")


class Dialog(Base):
    """对话详情表"""
    __tablename__ = "dialogs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    call_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("calls.id"), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker: Mapped[str] = mapped_column(String(20), nullable=False)  # ai / customer
    content: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # 关系
    call: Mapped["Call"] = relationship("Call", back_populates="dialogs")
