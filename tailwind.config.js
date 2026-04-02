/** @type {import('tailwindcss').Config} */
module.exports = {
  // 扫描 src 目录下所有的 vue 文件
  content: ['./index.html', './src/**/*.{html,js,ts,jsx,tsx,vue}'],
  theme: {
    extend: {},
  },
  plugins: [],
  // 禁用 preflight，这在小程序环境下很重要，防止基础样式冲突
  corePlugins: {
    preflight: false
  }
}