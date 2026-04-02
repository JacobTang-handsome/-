import { defineConfig } from 'vite';
import uni from '@dcloudio/vite-plugin-uni';
// 引入 weapp-tailwindcss 插件
import { UnifiedViteWeappTailwindcssPlugin } from 'weapp-tailwindcss/vite';

export default defineConfig({
  plugins: [
    uni(),
    // 启用小程序类名转换魔法
    UnifiedViteWeappTailwindcssPlugin()
  ],
});
