/** @type {import('tailwindcss').Config} */
module.exports = {
  // 扫描 src 目录下所有的 vue 文件
  content: ['./index.html', './src/**/*.{html,js,ts,jsx,tsx,vue}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eef2ff',
          100: '#e0e7ff',
          500: '#6366f1',
          600: '#4f46e5',
          700: '#4338ca',
        },
      },
      boxShadow: {
        card: '0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04)',
        'card-hover': '0 4px 12px rgba(15, 23, 42, 0.08)',
      },
    },
  },
  plugins: [],
  // 禁用 preflight，这在小程序环境下很重要，防止基础样式冲突
  corePlugins: {
    preflight: false
  }
}