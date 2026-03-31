module.exports = {
  apps: [{
    name: 'ppio-demo-server',
    script: 'python3',
    args: '-u demo_server.py',
    cwd: '/root/.openclaw/workspace/projects/hackathon-sandbox',
    env: {
      HTTPS_PROXY: 'http://127.0.0.1:7890',
      NOVITA_API_KEY: 'sk_SHEBsIG3815F6nbetYzOAUV51zds04ObObmV4ExE6no',
      PORT: '18898'
    },
    autorestart: true,
    max_restarts: 5,
    restart_delay: 3000
  }]
};
