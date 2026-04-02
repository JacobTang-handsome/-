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
/* 引入 Tailwind 基础样式 */
@tailwind base;
@tailwind components;
@tailwind utilities;

/* 这里可以放一些你自己的全局底层样式，比如背景色 */
page {
  background-color: #f5f7fa;
}
</style>
