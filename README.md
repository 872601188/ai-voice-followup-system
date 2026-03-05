# 智能AI语音回访系统

## 项目简介

基于多模态大模型的智能语音回访平台，通过集成语音识别(ASR)、自然语言处理(LLM)和语音合成(TTS)技术，实现全自动化的客户回访流程。

## 核心功能

- **回访任务管理**: 批量导入客户、外呼策略配置、话术模板管理、问卷逻辑配置
- **多模态语音交互**: 实时语音识别、大模型对话引擎、语音合成播报、全双工通信
- **智能对话控制**: 对话状态管理、意图识别、话题引导、上下文维护、人工转接
- **信息采集与结构化**: 关键信息提取、自动复述确认、回访报告生成、录音归档

## 技术栈

- **后端**: Python + FastAPI
- **ASR**: OpenAI Whisper / 阿里云ASR
- **LLM**: Kimi / OpenAI / Claude
- **TTS**: Edge-TTS / 阿里云TTS
- **数据库**: PostgreSQL + Redis
- **部署**: Docker + Docker Compose

## 快速开始

### 环境要求
- Python 3.11+
- Docker & Docker Compose
- Kimi API Key

### 安装部署

```bash
# 1. 克隆项目
git clone https://github.com/yourusername/ai-voice-followup-system.git
cd ai-voice-followup-system

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，配置 KIMI_API_KEY 等

# 3. 启动服务
docker-compose up -d

# 4. 访问服务
# API文档: http://localhost:8000/docs
```

### API接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/v1/tasks` | POST | 创建回访任务 |
| `/api/v1/tasks/{id}/customers/import` | POST | 批量导入客户 |
| `/api/v1/tasks/{id}/start` | POST | 启动任务 |
| `/ws/v1/calls/{id}` | WebSocket | 实时通话 |

## 项目结构

```
ai-voice-followup-system/
├── src/                    # 源代码
│   ├── api/               # API接口
│   ├── core/              # 核心配置
│   ├── models/            # 数据模型
│   └── services/          # 业务服务
├── docs/                  # 文档
├── config/                # 配置文件
├── scripts/               # 脚本工具
├── docker-compose.yml     # Docker部署
└── README.md              # 项目说明
```

## 详细文档

- [系统设计文档](docs/DESIGN.md)
- [API接口文档](http://localhost:8000/docs)

## 许可证

MIT License
