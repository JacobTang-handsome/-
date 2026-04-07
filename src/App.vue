<script>
import { useSessionStore } from './store/session';

export default {
  async onLaunch() {
    const session = useSessionStore();
    await session.initSession();
    console.log('App Launch')
  },
  onShow: function () {
    console.log('App Show')
  },
  onHide: function () {
    console.log('App Hide')
  },
}
</script>

<style>
/* 放弃 @tailwind 改用 @import，这在 UniApp 环境下更稳定 */
@import "tailwindcss/base";
@import "tailwindcss/components";
@import "tailwindcss/utilities";

page {
  background-color: #f1f5f9;
  color: #0f172a;
}

/* 小程序 / H5：去掉 button 默认边框与背景，避免「大块绿底」 */
button {
  margin: 0;
  padding: 0;
  line-height: inherit;
  font-size: inherit;
  background-color: transparent;
  border-radius: 0;
}

button::after {
  border: none !important;
}

.safe-bottom {
  padding-bottom: calc(24rpx + env(safe-area-inset-bottom));
}
</style>
