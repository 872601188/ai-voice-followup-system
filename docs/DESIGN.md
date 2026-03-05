# 智能AI语音回访系统 - 详细设计文档

## 一、系统架构设计

### 1.1 整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        接入层 (Gateway)                          │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐  │
│  │ Web管理端   │  │  REST API  │  │  WebSocket │  │  Webhook  │  │
│  │  (Vue3)    │  │            │  │  (实时通信) │  │  (回调)   │  │
│  └────────────┘  └────────────┘  └────────────┘  └───────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        服务层 (Services)                         │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐  │
│  │ 任务管理服务│  │ 语音交互服务│  │ 对话控制服务│  │ 数据采集服务│  │
│  │ Task Svc   │  │ Voice Svc  │  │ Dialog Svc │  │ Data Svc  │  │
│  └────────────┘  └────────────┘  └────────────┘  └───────────┘  │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐  │
│  │ 通知服务    │  │ 报表服务    │  │ 用户服务    │  │ 权限服务    │  │
│  │ Notify Svc │  │ Report Svc │  │ User Svc   │  │ Auth Svc  │  │
│  └────────────┘  └────────────┘  └────────────┘  └───────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        引擎层 (Engines)                          │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐  │
│  │ ASR引擎    │  │ LLM引擎    │  │ TTS引擎    │  │ 电话引擎    │  │
│  │ (Whisper) │  │  (Kimi)    │  │ (EdgeTTS) │  │  (SIP)    │  │
│  └────────────┘  └────────────┘  └────────────┘  └───────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        数据层 (Data)                             │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐  │
│  │ PostgreSQL │  │   Redis    │  │  MinIO     │  │ ClickHouse│  │
│  │ (业务数据) │  │  (缓存)    │  │ (文件存储) │  │ (日志分析) │  │
│  └────────────┘  └────────────┘  └────────────┘  └───────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 核心模块设计

#### 1.2.1 任务管理模块

**功能职责**:
- 回访任务CRUD
- 客户信息批量导入
- 外呼策略配置
- 话术模板管理
- 问卷逻辑配置

**数据模型**:
```python
class FollowUpTask:
    id: str                    # 任务ID
    name: str                  # 任务名称
    status: TaskStatus         # 任务状态
    template_id: str           # 话术模板ID
    schedule_config: dict      # 外呼策略配置
    created_at: datetime
    updated_at: datetime

class Customer:
    id: str
    name: str                  # 客户姓名
    phone: str                 # 联系电话
    business_no: str           # 业务单号
    task_id: str               # 关联任务
    status: CustomerStatus     # 回访状态
    call_history: list         # 通话记录
    
class Template:
    id: str
    name: str                  # 模板名称
    content: str               # 话术内容（支持变量）
    variables: list            # 变量定义
    questions: list            # 问题列表
    logic_rules: list          # 跳转逻辑
```

#### 1.2.2 语音交互模块

**功能职责**:
- 实时语音识别
- 语音合成播报
- 音频流管理
- 全双工通信

**核心流程**:
```
客户语音 → ASR → 文本 → LLM → 回复文本 → TTS → 播报给客户
              ↑                                    ↓
              └────────── 上下文维护 ←─────────────┘
```

**技术实现**:
- ASR: OpenAI Whisper (本地) / 阿里云ASR (云端)
- TTS: Edge-TTS (免费) / 阿里云TTS (商用)
- 音频格式: PCM 16kHz 16bit
- 延迟目标: < 500ms

#### 1.2.3 对话控制模块

**功能职责**:
- 对话状态管理
- 意图识别
- 话题引导
- 上下文维护
- 人工转接

**对话状态机**:
```
                    ┌──────────┐
         ┌─────────│  初始化   │─────────┐
         │         └────┬─────┘         │
         │              │               │
         ▼              ▼               ▼
   ┌──────────┐   ┌──────────┐   ┌──────────┐
   │ 开场白阶段 │   │ 核心问答  │   │ 结束语阶段 │
   │          │   │   阶段   │   │          │
   └────┬─────┘   └────┬─────┘   └────┬─────┘
        │              │              │
        └──────────────┴──────────────┘
                       │
                       ▼
                 ┌──────────┐
                 │  完成/转人工 │
                 └──────────┘
```

#### 1.2.4 数据采集模块

**功能职责**:
- 关键信息提取
- 结构化数据存储
- 回访报告生成
- 录音归档

**信息提取规则**:
```python
extraction_rules = {
    "satisfaction_score": {
        "type": "number",
        "range": [1, 5],
        "keywords": ["满意", "一般", "不满意"]
    },
    "feedback_text": {
        "type": "text",
        "max_length": 500
    },
    "contact_time": {
        "type": "datetime",
        "format": "%Y-%m-%d %H:%M"
    }
}
```

## 二、API接口设计

### 2.1 任务管理接口

```yaml
# 创建回访任务
POST /api/v1/tasks
Request:
  name: string
  template_id: string
  schedule_config:
    start_time: datetime
    end_time: datetime
    retry_count: int
    retry_interval: int
  
Response:
  id: string
  status: created

# 批量导入客户
POST /api/v1/tasks/{task_id}/customers/import
Request:
  file: multipart/form-data (Excel/CSV)
  
Response:
  total: int
  success: int
  failed: int
  errors: list

# 启动任务
POST /api/v1/tasks/{task_id}/start
Response:
  status: running
```

### 2.2 实时通话接口 (WebSocket)

```yaml
# 连接通话服务
WS /ws/v1/calls/{call_id}

# 客户端 → 服务端
{
  "type": "audio_stream",
  "data": "base64_encoded_pcm_audio"
}

# 服务端 → 客户端
{
  "type": "audio_stream",
  "data": "base64_encoded_pcm_audio"
}

{
  "type": "transcription",
  "text": "客户说的话",
  "is_final": true
}

{
  "type": "dialog_state",
  "state": "question_answering",
  "current_question": "请问您对我们的服务满意吗？"
}
```

## 三、数据库设计

### 3.1 ER图

```
┌──────────────┐       ┌──────────────┐       ┌──────────────┐
│  follow_up   │       │  customer    │       │   call_log   │
│    tasks     │1────N │              │1────N │              │
└──────────────┘       └──────────────┘       └──────────────┘
       │                                               │
       │                                               │
       │1                                              │1
       │                                               │
┌──────┴──────┐                               ┌──────┴──────┐
│  templates  │                               │ call_records│
└─────────────┘                               └─────────────┘
```

### 3.2 核心表结构

```sql
-- 回访任务表
CREATE TABLE follow_up_tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'created',
    template_id UUID REFERENCES templates(id),
    schedule_config JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 客户表
CREATE TABLE customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID REFERENCES follow_up_tasks(id),
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    business_no VARCHAR(100),
    status VARCHAR(50) DEFAULT 'pending',
    variables JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 通话记录表
CREATE TABLE call_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id),
    task_id UUID REFERENCES follow_up_tasks(id),
    status VARCHAR(50),
    duration INT,
    recording_url VARCHAR(500),
    transcription TEXT,
    extracted_data JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 对话详情表
CREATE TABLE dialog_details (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    call_id UUID REFERENCES call_records(id),
    sequence INT,
    speaker VARCHAR(20),  -- 'ai' or 'customer'
    content TEXT,
    audio_url VARCHAR(500),
    timestamp TIMESTAMP DEFAULT NOW()
);
```

## 四、部署架构

### 4.1 Docker Compose 部署

```yaml
version: '3.8'
services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/voice_followup
      - REDIS_URL=redis://redis:6379
      - KIMI_API_KEY=${KIMI_API_KEY}
    depends_on:
      - db
      - redis
      
  db:
    image: postgres:15
    volumes:
      - postgres_data:/var/lib/postgresql/data
      
  redis:
    image: redis:7-alpine
    
  worker:
    build: .
    command: celery -A tasks worker --loglevel=info
    depends_on:
      - redis
      - db
```

### 4.2 Kubernetes 部署

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: voice-followup-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: voice-followup-api
  template:
    metadata:
      labels:
        app: voice-followup-api
    spec:
      containers:
      - name: api
        image: voice-followup:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
```

## 五、性能指标

| 指标 | 目标值 | 说明 |
|------|--------|------|
| 语音识别延迟 | < 300ms | 端到端延迟 |
| 对话响应延迟 | < 500ms | 客户说完到AI开始播报 |
| 并发通话数 | 100+ | 单实例支持 |
| 识别准确率 | > 95% | 普通话场景 |
| 通话完成率 | > 80% | 成功完成回访比例 |

## 六、安全与合规

1. **数据加密**: 通话录音加密存储，敏感信息脱敏
2. **隐私保护**: 遵守《个人信息保护法》，获取用户同意
3. **通话标识**: 外呼号码需备案，播报AI身份
4. **审计日志**: 完整记录系统操作日志

---

*文档版本: v1.0*
*更新日期: 2026-03-05*
