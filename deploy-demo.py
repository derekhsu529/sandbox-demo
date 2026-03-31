"""
PPIO 模型测试台 - 一键部署
用法：
  python deploy-demo.py --customer "快手" --models "pa/claude-sonnet-4-6,moonshotai/kimi-k2.5,deepseek/deepseek-v3-0324"
"""
import os, sys, json, argparse, re, hashlib
from pathlib import Path

os.environ['NOVITA_API_KEY'] = os.environ.get('NOVITA_API_KEY', 'sk_SHEBsIG3815F6nbetYzOAUV51zds04ObObmV4ExE6no')
os.environ['HTTPS_PROXY'] = 'http://127.0.0.1:7890'

from novita_sandbox.code_interpreter import Sandbox
from novita_sandbox.artifact_hosting import DeploymentClient, is_successful

TEMPLATE_DIR = Path(__file__).parent / "model-tester"

# VPS 代理地址（用于 Demo 页调用 Claude 等内部模型）
PROXY_URL = "https://111.229.172.222"

# 模型显示信息
MODEL_CATALOG = {
    "pa/claude-sonnet-4-6": {
        "display": "Claude Sonnet 4.6", "provider": "Anthropic",
        "context": "200K", "maxOutput": "64K",
        "tools": True, "reasoning": False,
        "note": "综合能力强，指令遵循优秀"
    },
    "moonshotai/kimi-k2.5": {
        "display": "Kimi K2.5", "provider": "Moonshot",
        "context": "128K", "maxOutput": "32K",
        "tools": True, "reasoning": False,
        "note": "国内长上下文标杆，中文表现出色"
    },
    "moonshotai/kimi-k2-instruct": {
        "display": "Kimi K2", "provider": "Moonshot",
        "context": "128K", "maxOutput": "32K",
        "tools": True, "reasoning": False,
        "note": "Kimi 指令微调版，适合对话场景"
    },
    "deepseek/deepseek-v3-0324": {
        "display": "DeepSeek V3", "provider": "DeepSeek",
        "context": "128K", "maxOutput": "8K",
        "tools": True, "reasoning": False,
        "note": "开源性价比王者，代码能力强"
    },
    "deepseek/deepseek-v3.1": {
        "display": "DeepSeek V3.1", "provider": "DeepSeek",
        "context": "128K", "maxOutput": "8K",
        "tools": True, "reasoning": False,
        "note": "最新版本，综合提升"
    },
    "deepseek/deepseek-r1-0528": {
        "display": "DeepSeek R1", "provider": "DeepSeek",
        "context": "64K", "maxOutput": "32K",
        "tools": False, "reasoning": True,
        "note": "深度推理模型，复杂问题首选"
    },
    "zai-org/glm-5": {
        "display": "GLM-5", "provider": "Zhipu",
        "context": "128K", "maxOutput": "8K",
        "tools": True, "reasoning": False,
        "note": "智谱旗舰模型，中文数学能力强"
    },
    "zai-org/glm-4.5": {
        "display": "GLM-4.5", "provider": "Zhipu",
        "context": "128K", "maxOutput": "8K",
        "tools": True, "reasoning": False,
        "note": "智谱稳定版，适合生产环境"
    },
    "qwen/qwen3-235b-a22b-fp8": {
        "display": "Qwen3 235B", "provider": "Alibaba",
        "context": "128K", "maxOutput": "16K",
        "tools": True, "reasoning": True,
        "note": "阿里最强开源模型，MoE架构"
    },
    "qwen/qwen3-32b-fp8": {
        "display": "Qwen3 32B", "provider": "Alibaba",
        "context": "128K", "maxOutput": "16K",
        "tools": True, "reasoning": True,
        "note": "轻量高性价比，速度快"
    },
    "minimax/minimax-m2": {
        "display": "MiniMax M2", "provider": "MiniMax",
        "context": "1M", "maxOutput": "32K",
        "tools": True, "reasoning": False,
        "note": "超长上下文 100 万 Token"
    },
}

DEFAULT_MODELS = [
    "pa/claude-sonnet-4-6",
    "moonshotai/kimi-k2.5",
    "deepseek/deepseek-v3-0324",
]

def slug(name):
    s = re.sub(r'[^\x00-\x7F]', '', name)
    s = s.lower().replace(" ", "-").replace("/", "-")
    s = re.sub(r'[^a-z0-9-]', '', s)
    if not s or not s[0].isalpha():
        s = 'c' + hashlib.md5(name.encode()).hexdigest()[:6]
    return s

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--customer", default="Demo")
    p.add_argument("--models", default=",".join(DEFAULT_MODELS))
    args = p.parse_args()

    customer = args.customer
    model_ids = [m.strip() for m in args.models.split(",") if m.strip()]
    project_name = f"ppio-demo-{slug(customer)}"

    # 构建 models json（给 JS 用）
    models_js = json.dumps([
        {"id": mid, "display": MODEL_CATALOG.get(mid, {}).get("display", mid.split("/")[-1]),
         "provider": MODEL_CATALOG.get(mid, {}).get("provider", "PPIO")}
        for mid in model_ids
    ], ensure_ascii=False)

    # 构建 params json（参数对比表）
    params_js = json.dumps([
        {"name": MODEL_CATALOG.get(mid, {}).get("display", mid.split("/")[-1]),
         "provider": MODEL_CATALOG.get(mid, {}).get("provider", "PPIO"),
         "context": MODEL_CATALOG.get(mid, {}).get("context", "─"),
         "maxOutput": MODEL_CATALOG.get(mid, {}).get("maxOutput", "─"),
         "tools": MODEL_CATALOG.get(mid, {}).get("tools", False),
         "reasoning": MODEL_CATALOG.get(mid, {}).get("reasoning", False),
         "note": MODEL_CATALOG.get(mid, {}).get("note", "─")}
        for mid in model_ids
    ], ensure_ascii=False)

    print(f"\n🚀 部署 PPIO 模型测试台")
    print(f"   客户：{customer}")
    print(f"   模型：{', '.join(model_ids)}")
    print(f"   代理：{PROXY_URL}")
    print(f"   项目：{project_name}\n")

    # 注入参数到 HTML
    html = (TEMPLATE_DIR / "index.html").read_text()
    html = html.replace("__CUSTOMER_NAME__", customer)
    html = html.replace("__PROXY_URL__", PROXY_URL)
    html = html.replace("__MODELS_JSON__", models_js)
    html = html.replace("__PARAMS_JSON__", params_js)

    with (TEMPLATE_DIR / "Dockerfile").open() as f:
        dockerfile = f.read()

    sandbox = None
    try:
        print("[1/3] 启动 Sandbox...")
        sandbox = Sandbox.create(timeout=600)
        sandbox_id = sandbox.sandbox_id.split("-")[0]
        print(f"      {sandbox_id}")

        print("[2/3] 上传文件...")
        sandbox.commands.run("sudo mkdir -p /app && sudo chmod 777 /app")
        sandbox.files.write("/app/index.html", html.encode())
        print("      ✓ index.html（已注入参数）")

        print("[3/3] 构建 & 部署...")
        with DeploymentClient(api_key=os.environ['NOVITA_API_KEY']) as client:
            projects = list(client.list_projects())
            project = next((p for p in projects if p.name == project_name), None)
            if project:
                print(f"      复用项目：{project.id}")
            else:
                project = client.create_project(name=project_name)
                print(f"      新建项目：{project.id}")

            deployment = project.deploy(
                sandbox_id=sandbox_id,
                arti_dir="/app",
                dockerfile=dockerfile,
                message=f"PPIO Demo for {customer}",
                environment_variables={"NODE_ENV": "production"},
                http_port=80,
                check_health_path="/",
                wait=True,
                on_status_change=lambda d: print(f"      → {d.status.name}"),
            )

            if is_successful(deployment.status):
                project = client.get_project(project.id)
                url = getattr(project.endpoint, "default_url", None) if project.endpoint else None
                print(f"\n✅ 部署成功！")
                print(f"   {url}\n")
                return url
            else:
                print(f"\n❌ 失败：{deployment.status.name}")
                sys.exit(1)

    except Exception as e:
        import traceback; traceback.print_exc()
        sys.exit(1)
    finally:
        if sandbox:
            try: sandbox.kill(); print("   Sandbox 已清理")
            except: pass

if __name__ == "__main__":
    main()
