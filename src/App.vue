<script>
export default {
  onLaunch: function () {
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
/* 使用 import 语法更稳定，同时也能强制 Vite 刷新缓存 */
@import "tailwindcss/base";
@import "tailwindcss/components";
@import "tailwindcss/utilities";

/* 这里可以放一些你自己的全局底层样式，比如背景色 */
page {
  background-color: #f5f7fa;
}
</style>
