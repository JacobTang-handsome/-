# API 测试指南 - Phase 1

## 环境配置
```
BASE_URL: http://10.32.21.70:8000
Authorization Header: Bearer {token}
Content-Type: application/json
```

## 测试流程

### 1. 用户认证
#### 1.1 登录
```bash
curl -X POST http://10.32.21.70:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "your_username",
    "password": "your_password"
  }'
```
响应包含 `access` token（用于后续请求）和 `refresh` token。

### 2. 帖子管理

#### 2.1 获取我的帖子列表
```bash
curl -X GET "http://10.32.21.70:8000/api/v1/posts/?mine=1" \
  -H "Authorization: Bearer {your_token}"
```
预期状态码: 200
响应: 帖子对象数组

#### 2.2 创建新帖子
```bash
curl -X POST http://10.32.21.70:8000/api/v1/posts/ \
  -H "Authorization: Bearer {your_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "post_type": "parent",
    "subject": "初中数学一对一辅导",
    "content": "孩子初二数学需要辅导，重点是几何和代数。",
    "unlock_fee": "50.00"
  }'
```
预期状态码: 201
响应: 新创建的帖子对象，包含 id, author, created_at 等

#### 2.3 编辑帖子（PATCH）
```bash
curl -X PATCH http://10.32.21.70:8000/api/v1/posts/{post_id}/ \
  -H "Authorization: Bearer {your_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "subject": "初中数学一对一辅导(更新)",
    "unlock_fee": "60.00"
  }'
```
预期状态码: 200
验证: 只有帖子所有者可以编辑

#### 2.4 获取单个帖子
```bash
curl -X GET http://10.32.21.70:8000/api/v1/posts/{post_id}/ \
  -H "Authorization: Bearer {your_token}"
```
预期状态码: 200

#### 2.5 上下架切换
```bash
curl -X POST http://10.32.21.70:8000/api/v1/posts/{post_id}/toggle_active/ \
  -H "Authorization: Bearer {your_token}" \
  -H "Content-Type: application/json" \
  -d '{}'
```
预期状态码: 200
验证: 帖子 is_active 状态反转

#### 2.6 删除帖子（软删除）
```bash
curl -X DELETE http://10.32.21.70:8000/api/v1/posts/{post_id}/ \
  -H "Authorization: Bearer {your_token}"
```
预期状态码: 204
验证: 帖子不会硬删除，is_active 变为 False

### 3. 收藏管理

#### 3.1 获取收藏列表
```bash
curl -X GET http://10.32.21.70:8000/api/v1/favorites/ \
  -H "Authorization: Bearer {your_token}"
```
预期状态码: 200
响应: 包含 post 对象的 favorite 数组

#### 3.2 检查帖子是否被收藏
```bash
curl -X GET "http://10.32.21.70:8000/api/v1/favorites/check/?post_id={post_id}" \
  -H "Authorization: Bearer {your_token}"
```
预期状态码: 200
响应: `{"is_favorited": true/false}`

#### 3.3 获取收藏统计
```bash
curl -X GET "http://10.32.21.70:8000/api/v1/favorites/count/?post_id={post_id}" \
  -H "Authorization: Bearer {your_token}"
```
预期状态码: 200
响应: `{"count": number}`

#### 3.4 添加到收藏
```bash
curl -X POST http://10.32.21.70:8000/api/v1/favorites/ \
  -H "Authorization: Bearer {your_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "post": {post_id}
  }'
```
预期状态码: 201
验证: 不能重复收藏同一帖子

#### 3.5 移除收藏
```bash
curl -X DELETE http://10.32.21.70:8000/api/v1/favorites/{favorite_id}/ \
  -H "Authorization: Bearer {your_token}"
```
预期状态码: 204

### 4. 消息管理

#### 4.1 获取消息列表
```bash
curl -X GET http://10.32.21.70:8000/api/v1/messages/ \
  -H "Authorization: Bearer {your_token}"
```
预期状态码: 200
响应: 消息对象数组

#### 4.2 标记消息已读
```bash
curl -X PATCH http://10.32.21.70:8000/api/v1/messages/{message_id}/ \
  -H "Authorization: Bearer {your_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "is_read": true
  }'
```
预期状态码: 200

### 5. 简历管理

#### 5.1 获取我的简历
```bash
curl -X GET http://10.32.21.70:8000/api/v1/resumes/ \
  -H "Authorization: Bearer {your_token}"
```
预期状态码: 200
响应: 简历对象数组（通常只有一条）

#### 5.2 创建简历
```bash
curl -X POST http://10.32.21.70:8000/api/v1/resumes/ \
  -H "Authorization: Bearer {your_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "education": "本科",
    "school": "北京大学",
    "major": "计算机科学与技术",
    "graduation_year": 2024,
    "expected_subject": "编程",
    "intro": "我有多年编程经验...",
    "experience": "曾在..."
  }'
```
预期状态码: 201

#### 5.3 更新简历
```bash
curl -X PATCH http://10.32.21.70:8000/api/v1/resumes/{resume_id}/ \
  -H "Authorization: Bearer {your_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "education": "硕士",
    "intro": "更新的自我介绍..."
  }'
```
预期状态码: 200

## 权限验证测试

### 权限检查清单
- [ ] 用户只能编辑自己的帖子
- [ ] 用户只能删除自己的帖子
- [ ] 用户只能切换自己帖子的状态
- [ ] 用户可以收藏任何帖子
- [ ] 用户不能重复收藏同一帖子
- [ ] 未登录的请求返回 401

### 权限测试示例
```bash
# 尝试编辑别人的帖子（应该失败）
curl -X PATCH http://10.32.21.70:8000/api/v1/posts/{other_user_post_id}/ \
  -H "Authorization: Bearer {your_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "subject": "黑客试图修改"
  }'
# 预期状态码: 403 Forbidden
```

## 软删除验证

```bash
# 删除帖子
curl -X DELETE http://10.32.21.70:8000/api/v1/posts/{post_id}/ \
  -H "Authorization: Bearer {your_token}"

# 验证软删除 - 获取我的帖子，不应该出现已删除的帖子
curl -X GET "http://10.32.21.70:8000/api/v1/posts/?mine=1" \
  -H "Authorization: Bearer {your_token}"

# 使用 Django admin 可以看到数据库中 is_active=False 的记录仍然存在
```

## 搜索和过滤

### 搜索帖子
```bash
curl -X GET "http://10.32.21.70:8000/api/v1/posts/?search=数学" \
  -H "Authorization: Bearer {your_token}"
```

### 按类型过滤
```bash
curl -X GET "http://10.32.21.70:8000/api/v1/posts/?post_type=parent" \
  -H "Authorization: Bearer {your_token}"
```

### 分页
```bash
curl -X GET "http://10.32.21.70:8000/api/v1/posts/?page=1&page_size=10" \
  -H "Authorization: Bearer {your_token}"
```

## 常见错误和解决方案

| 状态码 | 错误信息 | 解决方案 |
|--------|--------|--------|
| 401 | Unauthorized | 检查 token 是否有效或已过期，需要刷新 token |
| 403 | Permission Denied | 检查用户是否是资源的所有者 |
| 404 | Not Found | 检查资源 ID 是否正确 |
| 400 | Bad Request | 检查请求体 JSON 格式和必填字段 |
| 409 | Conflict | 重复添加收藏（同一用户不能重复收藏） |

## 完整测试场景

### 场景 1: 发布并管理帖子
1. ✅ 创建新帖子
2. ✅ 验证帖子出现在 "我的帖子" 列表中
3. ✅ 编辑帖子内容
4. ✅ 切换帖子上下架状态
5. ✅ 查看已上架的帖子显示正确状态
6. ✅ 删除帖子（验证软删除）

### 场景 2: 收藏帖子
1. ✅ 搜索帖子
2. ✅ 添加帖子到收藏
3. ✅ 验证帖子出现在收藏列表
4. ✅ 检查帖子收藏状态
5. ✅ 从收藏中移除帖子
6. ✅ 验证帖子不再在收藏列表中

### 场景 3: 消息和简历
1. ✅ 获取消息列表
2. ✅ 标记消息已读
3. ✅ 创建简历
4. ✅ 更新简历信息
