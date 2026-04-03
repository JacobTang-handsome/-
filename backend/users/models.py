from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class CustomUser(AbstractUser):
    """
    继承 AbstractUser；登录主键为 wechat_openid（微信静默登录），
    手机号 phone 用于业务展示/绑定，可与 openid 并存。
    """
    # 不强依赖 Django 默认 username 作为登录名；可留空，由后台或 openid 生成展示名
    username = models.CharField(_('username'), max_length=150, blank=True, null=True)

    phone = models.CharField(
        _('phone'),
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text=_('手机号，业务侧唯一标识，可与微信绑定'),
    )
    wechat_openid = models.CharField(
        _('WeChat openid'),
        max_length=128,
        unique=True,
        db_index=True,
        help_text=_('微信小程序用户唯一标识，作为登录主键'),
    )
    wechat_unionid = models.CharField(max_length=128, null=True, blank=True, db_index=True)
    nickname = models.CharField(max_length=150, blank=True)
    avatar_url = models.URLField(blank=True)

    USERNAME_FIELD = 'wechat_openid'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'users_customuser'
        verbose_name = _('user')
        verbose_name_plural = _('users')

    def __str__(self):
        return self.nickname or self.phone or self.wechat_openid
