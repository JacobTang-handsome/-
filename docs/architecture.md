# 云天鸽架构

## Runtime Layout

```text
微信小程序 src/
  -> 微信云托管 Django backend/
  -> 轻量服务器 PostgreSQL/PostGIS + Redis server-infra/
  -> 腾讯云 COS
```

`src/` 是微信小程序端，负责登录、发帖、支付入口、文件选择和 COS 直传。

`backend/` 是微信云托管后端，负责微信登录、JWT 鉴权、业务 API、支付回调、COS 上传签名、PostgreSQL/Redis 访问。

`server-infra/` 只用于自有轻量服务器，运行 PostgreSQL/PostGIS、Redis、备份和运维脚本。

## Storage Rules

- 用户上传的头像、学生证、资质证明、帖子图片、举报证据全部直传 COS。
- 后端不保存用户文件，只保存 `files` 表元数据。
- 数据库保存 `file_key`、`file_url`、`owner_user_id`、`file_type`、`mime_type`、`size`、`created_at`。
- PostgreSQL 和 Redis 不暴露公网，生产只允许内网、VPN、SSH tunnel 或云托管安全通道访问。

