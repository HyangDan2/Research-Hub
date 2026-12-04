import { defineConfig } from 'vitest/config';

export default defineConfig({
  // The sandbox has no /etc/hosts entry for "localhost"; bind the test server to
  // the loopback address explicitly so `vitest run` starts.
  server: { host: '127.0.0.1', hmr: false },
  test: {
    environment: 'node',
    include: ['tests/**/*.test.{ts,tsx}'],
    reporters: ['default'],
  },
});
