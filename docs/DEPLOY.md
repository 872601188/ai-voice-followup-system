# 智能AI语音回访系统 - 部署指南

## 系统要求

- Docker 20.10+
- Docker Compose 2.0+
- 4核8G内存（最低配置）
- 50GB磁盘空间

## 快速部署

### 1. 克隆代码

```bash
git clone https://github.com/yourusername/ai-voice-followup-system.git
cd ai-voice-followup-system
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# Kimi API配置（必填）
KIMI_API_KEY=your_kimi_api_key_here

# 数据库配置（可选，默认使用Docker内部）
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/voice_followup
REDIS_URL=redis://redis:6379/0

# ASR/TTS配置
ASR_PROVIDER=whisper
TTS_PROVIDER=edge

# 其他配置
DEBUG=false
LOG_LEVEL=INFO
```

### 3. 启动服务

```bash
docker-compose up -d
```

### 4. 初始化数据库

```bash
docker-compose exec app alembic upgrade head
```

### 5. 访问服务

- API文档: http://localhost:8000/docs
- 管理后台: http://localhost:80

## 服务说明

| 服务 | 端口 | 说明 |
|------|------|------|
| app | 8000 | 主应用API |
| worker | - | Celery任务处理器 |
| beat | - | Celery定时任务 |
| db | 5432 | PostgreSQL数据库 |
| redis | 6379 | Redis缓存 |
| nginx | 80/443 | 反向代理 |

## 常用命令

```bash
# 查看日志
docker-compose logs -f app

# 重启服务
docker-compose restart app

# 停止服务
docker-compose down

# 更新代码后重新构建
docker-compose up -d --build

# 进入容器
docker-compose exec app bash

# 数据库迁移
docker-compose exec app alembic revision --autogenerate -m "描述"
docker-compose exec app alembic upgrade head
```

## 前端开发

```bash
cd frontend
npm install
npm run dev
```

## 生产环境配置

### 1. 配置HTTPS

将SSL证书放入 `nginx/ssl/` 目录：
- `cert.pem` - 证书
- `key.pem` - 私钥

### 2. 修改nginx配置

编辑 `nginx/nginx.conf` 启用HTTPS。

### 3. 配置域名

修改 `docker-compose.yml` 中的环境变量：

```yaml
environment:
  - ALLOWED_HOSTS=your-domain.com
```

## 监控与维护

### 查看服务状态

```bash
docker-compose ps
```

### 备份数据库

```bash
docker-compose exec db pg_dump -U postgres voice_followup > backup.sql
```

### 恢复数据库

```bash
docker-compose exec -T db psql -U postgres voice_followup < backup.sql
```

## 故障排查

### 服务无法启动

```bash
# 检查日志
docker-compose logs app

# 检查端口占用
netstat -tlnp | grep 8000
```

### 数据库连接失败

```bash
# 检查数据库状态
docker-compose exec db pg_isready -U postgres

# 重置数据库（会丢失数据）
docker-compose down -v
docker-compose up -d
```

## 更新升级

```bash
# 拉取最新代码
git pull origin main

# 重新构建并启动
docker-compose up -d --build

# 执行数据库迁移
docker-compose exec app alembic upgrade head
```

## 技术支持

如有问题，请提交 Issue 或联系开发团队。
