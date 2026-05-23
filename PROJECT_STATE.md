# PROJECT_STATE.md

## Project

my-tutor-platform

微信小程序家教/陪练平台。

目标：
建立一个围绕：
- 用户找家教
- 教师展示资料
- 发布需求
- 基于地理位置匹配
- 交易与互动

的完整业务闭环。

---

# Current Tech Stack

## Frontend
- uni-app
- Vue 3
- Vite
- Tailwind CSS
- WeChat Mini Program

Main frontend directory:
- src/

---

## Backend
- Django
- Django REST Framework
- PostgreSQL + PostGIS
- Redis
- Celery

Main backend directory:
- backend/

---

## Infrastructure
- Docker
- Tencent COS
- WeChat Cloud Hosting

Infra-related:
- Dockerfile
- docker-compose.yml
- server-infra/

---

# Core Django Apps

- users
- profiles
- posts
- locations
- interactions
- transactions
- wallet

---

# API Structure

- /api/health/
- /api/
- /api/v1/

---

# Current Architecture

Frontend:
WeChat Mini Program
↓
Django REST API
↓
PostgreSQL/PostGIS
↓
Redis/Celery
↓
Tencent COS

---

# Important Constraints

- Main target platform is WeChat Mini Program
- Backend should remain cloud-deployable
- Prefer modular APIs
- Avoid breaking Docker deployment
- Avoid changing DB schema unless necessary

---

# Current Development Priorities

Current focus:
- stabilize backend APIs
- optimize frontend interaction
- improve deployment workflow
- reduce AI coding token cost
- modularize context

---

# AI Coding Rules

IMPORTANT:
- Do NOT scan the entire repo
- Only read files directly related to the task
- Avoid recursive analysis
- Avoid re-reading unrelated frontend/backend files
- Do not summarize the whole project repeatedly

When debugging:
1. Identify exact related module
2. Read minimum necessary files
3. Propose fix
4. Stop

---

# Context Strategy

For every new task:
- start a new session
- include only:
  - this PROJECT_STATE
  - current goal
  - relevant files

Avoid long conversations.

---

# Current Known Areas

Frontend:
- auth flow
- post publishing
- profile pages
- request/search pages

Backend:
- authentication
- profile management
- location features
- interaction system
- transaction flow

Infrastructure:
- Docker deployment
- COS storage
- Celery async tasks
- WeChat cloud container support