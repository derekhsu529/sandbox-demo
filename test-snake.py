import os, sys
from pathlib import Path

os.environ['NOVITA_API_KEY'] = 'sk_SHEBsIG3815F6nbetYzOAUV51zds04ObObmV4ExE6no'
os.environ['HTTPS_PROXY'] = 'http://127.0.0.1:7890'

from novita_sandbox.code_interpreter import Sandbox
from novita_sandbox.artifact_hosting import DeploymentClient, is_successful

SNAKE_DIR = Path(__file__).parent / "Novita-CollabHub/examples/agent-artifacts-hosting/snake-game-static"
ARTI_DIR = "/app"

with open(SNAKE_DIR / "Dockerfile") as f:
    DOCKERFILE = f.read()

sandbox = None
try:
    print("[1/3] Creating sandbox...")
    sandbox = Sandbox.create(timeout=600)
    sandbox_id = sandbox.sandbox_id.split("-")[0]
    print(f"  Sandbox: {sandbox.sandbox_id}")

    print("[2/3] Uploading files...")
    sandbox.commands.run(f"sudo mkdir -p {ARTI_DIR} && sudo chmod 777 {ARTI_DIR}")
    
    for fpath in SNAKE_DIR.rglob("*"):
        if fpath.is_file() and fpath.name not in ["novita.Dockerfile", "README.md"]:
            rel = fpath.relative_to(SNAKE_DIR)
            remote_path = f"{ARTI_DIR}/{rel}"
            remote_dir = str(Path(remote_path).parent)
            sandbox.commands.run(f"mkdir -p {remote_dir}")
            sandbox.files.write(remote_path, fpath.read_bytes())
            print(f"  ✓ {rel}")

    r = sandbox.commands.run(f"find {ARTI_DIR} -type f")
    print(f"  Files in /app:\n{r.stdout}")

    print("[3/3] Deploying...")
    with DeploymentClient(api_key=os.environ['NOVITA_API_KEY']) as client:
        projects = list(client.list_projects())
        project = next((p for p in projects if p.name == "ppio-snake-test"), None)
        if project:
            print(f"  Reusing project: {project.id}")
        else:
            project = client.create_project(name="ppio-snake-test", description="PPIO Snake Test")
            print(f"  Created project: {project.id}")

        deployment = project.deploy(
            sandbox_id=sandbox_id,
            arti_dir=ARTI_DIR,
            dockerfile=DOCKERFILE,
            message="snake-game-static",
            environment_variables={"NODE_ENV": "production"},
            http_port=80,
            check_health_path="/",
            wait=True,
            on_status_change=lambda d: print(f"  → {d.status.name}"),
        )

        if is_successful(deployment.status):
            project = client.get_project(project.id)
            url = getattr(project.endpoint, "default_url", None) if project.endpoint else None
            print(f"\n✅ SUCCESS! Deployment ID: {deployment.id}")
            print(f"   URL: {url or '(check Novita dashboard)'}")
        else:
            print(f"\n❌ FAILED: {deployment.status.name}")
            sys.exit(1)

except Exception as e:
    import traceback; traceback.print_exc()
    sys.exit(1)
finally:
    if sandbox:
        try: sandbox.kill(); print("\nSandbox cleaned up.")
        except: pass
