import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig({
  plugins: [react(), {
    name: 'local-webauthn-origin',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        // Match the default RP ID/origin without forwarding form values or secrets.
        const port = server.config.server.port;
        if (req.headers.host === `127.0.0.1:${port}` && ['GET', 'HEAD'].includes(req.method) && req.headers.accept?.includes('text/html')) {
          res.writeHead(302, { Location: `http://localhost:${port}${req.url.startsWith('/') ? req.url : '/'}`, 'Cache-Control': 'no-store' });
          res.end();
          return;
        }
        next();
      });
    },
  }],
  server: { proxy: { '/api': process.env.V2_API_TARGET || 'http://127.0.0.1:8002' } },
});
