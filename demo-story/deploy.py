import os
os.environ['NOVITA_API_KEY'] = 'sk_SHEBsIG3815F6nbetYzOAUV51zds04ObObmV4ExE6no'
os.environ['HTTPS_PROXY'] = 'http://127.0.0.1:7890'

from pathlib import Path
from novita_sandbox.code_interpreter import Sandbox
from novita_sandbox.artifact_hosting import DeploymentClient, is_successful

html = Path('/root/.openclaw/workspace/projects/hackathon-sandbox/demo-story/index.html').read_text()
dockerfile = Path('/root/.openclaw/workspace/projects/hackathon-sandbox/model-tester/Dockerfile').read_text()

print('Creating sandbox...')
sandbox = Sandbox.create(timeout=600)
sandbox_id = sandbox.sandbox_id.split('-')[0]
print(f'Sandbox ID: {sandbox_id}')

sandbox.commands.run('sudo mkdir -p /app && sudo chmod 777 /app')
sandbox.files.write('/app/index.html', html.encode())
print('Files uploaded.')

with DeploymentClient(api_key=os.environ['NOVITA_API_KEY']) as client:
    print('Creating project...')
    project = client.create_project(name='ppio-demo-story')
    print(f'Project ID: {project.id}')
    
    print('Deploying...')
    deployment = project.deploy(
        sandbox_id=sandbox_id,
        arti_dir='/app',
        dockerfile=dockerfile,
        message='Demo Story v1',
        http_port=80,
        check_health_path='/',
        wait=True,
        on_status_change=lambda d: print(f'  → {d.status.name}'),
    )
    
    if is_successful(deployment.status):
        project = client.get_project(project.id)
        url = project.endpoint.default_url
        print(f'\n✅ URL: {url}')
    else:
        print(f'\n❌ Deployment failed: {deployment.status}')

sandbox.kill()
print('Sandbox killed.')
