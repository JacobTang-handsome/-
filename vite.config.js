import { defineConfig } from 'vite';
import uniModule from '@dcloudio/vite-plugin-uni';
import { UnifiedViteWeappTailwindcssPlugin } from 'weapp-tailwindcss/vite';
import tailwindcss from 'tailwindcss';
import autoprefixer from 'autoprefixer';

const uniPluginFactory =
  typeof uniModule === 'function'
    ? uniModule
    : typeof uniModule?.default === 'function'
      ? uniModule.default
      : typeof uniModule?.default?.default === 'function'
        ? uniModule.default.default
        : null;

if (!uniPluginFactory) {
  throw new Error('Unable to resolve @dcloudio/vite-plugin-uni export shape.');
}

export default defineConfig({
  plugins: [
    uniPluginFactory(),
    UnifiedViteWeappTailwindcssPlugin({
      rem2rpx: true,
      appType: 'uni-app',
    }),
  ],
  css: {
    postcss: {
      plugins: [tailwindcss(), autoprefixer()],
    },
  },
});
