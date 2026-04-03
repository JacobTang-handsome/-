# 家教平台 · Django API

面向微信小程序的**无状态 JWT** 后端；**不要使用 Session/Cookie 作为小程序登录态**。

## 关键约定

1. **`AUTH_USER_MODEL = 'users.CustomUser'`**  
   已在首次迁移前配置；`CustomUser` 继承 `AbstractUser`，`USERNAME_FIELD = 'wechat_openid'`（手机号 `phone` 为业务字段，可后续绑定）。

2. **认证**  
   - `POST /api/auth/wechat/`  body: `{"code":"<wx.login 的 code>"}` → 返回 `access`、`refresh`、`user`。  
   - 小程序请求头：`Authorization: Bearer <access>`。  
   - 刷新：`POST /api/auth/token/refresh/` body: `{"refresh":"<refresh>"}`。

3. **开发环境无微信密钥**  
   复制 `.env.example` 为 `.env`；未配置 `WECHAT_MINI_APPID` / `SECRET` 时，服务端会对 `code` 生成 **mock openid**（仅本地调试）。

4. **查询与事务**  
   - 外键、一对一：列表/详情用 `select_related`。  
   - 多对多、反查多行：用 `prefetch_related`。  
   - 资金类逻辑：见 `wallet/services.py` 中 `transaction.atomic` + `select_for_update` 示例。

## 本地运行

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
# USERNAME_FIELD 为 wechat_openid，可填例如 dev_admin_openid
python manage.py runserver
```

管理后台：`http://127.0.0.1:8000/admin/`

## 小程序侧

在微信公众平台配置服务器域名（request 合法域名）为你的 HTTPS API 域名；本地调试可在开发者工具中勾选「不校验合法域名」。
