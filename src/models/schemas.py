"""
数据模型定义
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ============== 枚举类型 ==============

class TaskStatus(str, Enum):
    """任务状态"""
    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class CustomerStatus(str, Enum):
    """客户回访状态"""
    PENDING = "pending"
    CALLING = "calling"
    COMPLETED = "completed"
    FAILED = "failed"
    NO_ANSWER = "no_answer"
    BUSY = "busy"


class CallStatus(str, Enum):
    """通话状态"""
    INITIATED = "initiated"
    CONNECTED = "connected"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    TRANSFERRED = "transferred"


# ============== 任务相关模型 ==============

class ScheduleConfig(BaseModel):
    """外呼策略配置"""
    start_time: datetime
    end_time: datetime
    retry_count: int = Field(default=3, ge=0, le=10)
    retry_interval: int = Field(default=300, ge=60)  # 秒
    call_interval: int = Field(default=10, ge=0)  # 通话间隔


class TaskBase(BaseModel):
    """任务基础模型"""
    name: str = Field(..., min_length=1, max_length=255)
    template_id: UUID
    schedule_config: ScheduleConfig


class TaskCreate(TaskBase):
    """创建任务"""
    pass


class TaskUpdate(BaseModel):
    """更新任务"""
    name: Optional[str] = None
    schedule_config: Optional[ScheduleConfig] = None


class TaskResponse(TaskBase):
    """任务响应模型"""
    id: UUID
    status: TaskStatus
    total_customers: int = 0
    completed_customers: int = 0
    failed_customers: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============== 客户相关模型 ==============

class CustomerBase(BaseModel):
    """客户基础模型"""
    name: str = Field(..., min_length=1, max_length=100)
    phone: str = Field(..., min_length=1, max_length=20)
    business_no: Optional[str] = Field(None, max_length=100)
    variables: Dict[str, Any] = Field(default_factory=dict)


class CustomerCreate(CustomerBase):
    """创建客户"""
    task_id: UUID


class CustomerResponse(CustomerBase):
    """客户响应模型"""
    id: UUID
    task_id: UUID
    status: CustomerStatus
    call_count: int = 0
    last_call_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class CustomerImportResponse(BaseModel):
    """客户导入响应"""
    total: int
    success: int
    failed: int
    errors: List[Dict[str, Any]]


# ============== 话术模板相关模型 ==============

class Question(BaseModel):
    """问题定义"""
    id: str
    text: str
    type: str = "single"  # single / multiple / open
    options: Optional[List[str]] = None
    required: bool = True


class LogicRule(BaseModel):
    """逻辑跳转规则"""
    question_id: str
    condition: str  # 条件表达式
    target_question_id: str


class TemplateBase(BaseModel):
    """话术模板基础模型"""
    name: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    variables: List[str] = Field(default_factory=list)
    questions: List[Question] = Field(default_factory=list)
    logic_rules: List[LogicRule] = Field(default_factory=list)


class TemplateCreate(TemplateBase):
    """创建模板"""
    pass


class TemplateResponse(TemplateBase):
    """模板响应模型"""
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============== 通话相关模型 ==============

class CallBase(BaseModel):
    """通话基础模型"""
    customer_id: UUID
    task_id: UUID


class CallCreate(CallBase):
    """创建通话"""
    pass


class CallResponse(CallBase):
    """通话响应模型"""
    id: UUID
    status: CallStatus
    duration: Optional[int] = None  # 秒
    recording_url: Optional[str] = None
    transcription: Optional[str] = None
    extracted_data: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    ended_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DialogDetail(BaseModel):
    """对话详情"""
    id: UUID
    call_id: UUID
    sequence: int
    speaker: str  # ai / customer
    content: str
    timestamp: datetime


# ============== 报表相关模型 ==============

class TaskStats(BaseModel):
    """任务统计"""
    task_id: UUID
    total_customers: int
    completed: int
    failed: int
    pending: int
    completion_rate: float
    avg_duration: Optional[float] = None


class DailyReport(BaseModel):
    """日报"""
    date: str
    total_calls: int
    completed_calls: int
    failed_calls: int
    avg_duration: float
    satisfaction_score: Optional[float] = None


# ============== WebSocket消息模型 ==============

class WSMessage(BaseModel):
    """WebSocket消息"""
    type: str
    data: Dict[str, Any]


class AudioStreamMessage(BaseModel):
    """音频流消息"""
    type: str = "audio_stream"
    data: str  # base64编码的音频数据


class TranscriptionMessage(BaseModel):
    """转写消息"""
    type: str = "transcription"
    text: str
    is_final: bool


class DialogStateMessage(BaseModel):
    """对话状态消息"""
    type: str = "dialog_state"
    state: str
    current_question: Optional[str] = None
