# PPIO Sandbox POC 生成器 — 项目启动文档

> 写给 Claude Code 的完整上下文。直接从这里接手，不需要额外解释。

---

## 项目目标

做一个**内部工具**，让 CSM / 销售人员无需研发资源，
在 1 分钟内为客户生成一个定制化的「模型测试 Demo 页」并发布上线。

**最终用户体验：**
1. CSM 填写：客户名 + 测试场景 + 要展示的模型（2-3 个）
2. 点「生成 Demo」
3. 右侧实时滚动日志，看到 Sandbox 创建、代码生成、Docker 构建、部署过程
4. ~60 秒后出现一个公开 URL，比如 `kuaishou-test.novita.space`
5. 点进去是一个带客户名的模型对比测试页，可以直接输 prompt 测试

---

## 技术架构

```
前端（Next.js）
  ├── 表单：客户名 / 场景 / 模型选择
  ├── WebSocket 实时日志流
  └── 部署成功后展示 URL

后端（FastAPI + Python）
  ├── POST /deploy  接收表单参数
  ├── 动态生成模型测试页代码（填入客户名、预置模型列表）
  ├── 调用 Novita Sandbox SDK 创建沙箱、构建、部署
  └── WebSocket 推送实时日志

Sandbox 模板
  └── 一个静态/轻量 React 页，调 PPIO LLM API，支持多模型对比
```

---

## 关键 API — Novita Artifact Hosting SDK

```python
pip install novita-sandbox
```

**核心流程（来自官方示例）：**

```python
from novita_sandbox.code_interpreter import Sandbox
from novita_sandbox.artifact_hosting import DeploymentClient, is_successful

# 1. 创建 Sandbox（从预先构建好的模板启动）
sandbox = Sandbox.create(template="model-tester", timeout=600)
sandbox_id = sandbox.sandbox_id.split("-")[0]

# 2. 在 Sandbox 里修改代码（注入客户名、模型列表等参数）
sandbox.commands.run(f'sed -i "s/CUSTOMER_NAME/{customer_name}/g" /app/src/config.js')

# 3. 部署
with DeploymentClient(api_key=NOVITA_API_KEY) as client:
    project = client.create_project(name=f"{customer_slug}-demo")
    deployment = project.deploy(
        sandbox_id=sandbox_id,
        arti_dir="/app",
        dockerfile=dockerfile_content,
        environment_variables={"PPIO_API_KEY": PPIO_API_KEY},
        http_port=3000,
        wait=True,
        on_status_change=lambda d: push_log(f"Status: {d.status.name}"),
    )

# 4. 拿 URL
project = client.get_project(project.id)
url = project.endpoint.default_url  # e.g. "https://kuaishou-demo.novita.space"
```

**环境变量：**
```
NOVITA_API_KEY=xxx     # Novita 控制台申请
PPIO_API_KEY=xxx       # PPIO 平台 API Key（供模板内调用 LLM）
```

---

## 今晚第一步：验证流程跑通

**目标**：用官方的 `snake-game-static` 例子跑通，拿到真实 URL。

```bash
git clone https://github.com/novitalabs/Novita-CollabHub.git
cd Novita-CollabHub/examples/agent-artifacts-hosting

# 配置 API Key
cp .env.example .env
echo "NOVITA_API_KEY=你的key" >> .env

# 构建模板（只需执行一次）
cd snake-game-static
novita-sandbox-cli template build -d ./novita.Dockerfile -n snake-game-static
cd ..

# 部署！
python app.py \
  --template snake-game-static \
  --project-name my-test-game \
  --dockerfile snake-game-static/Dockerfile \
  --http-port 80
```

成功后应该看到：
```
Deployment successful! (ID: dep_xxx)
  URL: https://my-test-game.novita.space
```

---

## 下一步：构建自己的模型测试页模板

**模板要做什么：**
- 一个轻量的 Chat UI（React 或纯 HTML+JS 都行）
- 支持多模型并排对比（2-3 个模型同时回答同一个 prompt）
- 顶部展示客户 logo/名称（通过环境变量注入）
- 调用 PPIO LLM API（OpenAI 兼容格式）

**推荐实现方式：**
纯 HTML + Vanilla JS，用 Nginx Dockerfile，零依赖，构建最快：

```html
<!-- index.html 核心逻辑 -->
<script>
const MODELS = window.__MODELS__ || ['glm-5', 'kimi-k2.5'];
const CUSTOMER = window.__CUSTOMER__ || 'Demo';
const API_KEY = '%%PPIO_API_KEY%%'; // 构建时替换

async function testModel(model, prompt) {
  const res = await fetch('https://api.ppinfra.com/v3/openai/chat/completions', {
    method: 'POST',
    headers: { 'Authorization': `Bearer ${API_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ model, messages: [{ role: 'user', content: prompt }], stream: true })
  });
  // 流式解析...
}
</script>
```

**Novita Dockerfile（静态站）：**
```dockerfile
FROM nginx:alpine
COPY . /usr/share/nginx/html/
RUN chmod -R 755 /usr/share/nginx/html/
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

---

## 完整项目目录结构

```
hackathon-sandbox/
├── backend/
│   ├── main.py          # FastAPI，提供 /deploy WebSocket 接口
│   ├── deploy.py        # 封装 Novita SDK 调用逻辑
│   └── requirements.txt
├── frontend/
│   ├── app/
│   │   └── page.tsx     # 主页面：表单 + 日志 + URL 展示
│   └── package.json
├── template/            # 被部署的"模型测试页"应用
│   ├── index.html
│   ├── style.css
│   ├── main.js
│   ├── Dockerfile       # Nginx 静态部署
│   └── novita.Dockerfile # 模板构建用
└── BRIEF.md             # 本文件
```

---

## 开发顺序建议

1. **先跑通 snake-game** 验证 API Key 和 SDK 可用（今晚）
2. **写 template/**：模型测试页，先本地跑通 LLM 调用
3. **构建 Sandbox 模板**：`novita-sandbox-cli template build`
4. **写 backend/deploy.py**：封装部署流程，先命令行调用验证
5. **写 FastAPI WebSocket 接口**：把日志推流出来
6. **写前端页面**：表单 + 日志流 + URL 展示

---

## 参考资料

- Novita 接入文档：https://docs.google.com/document/d/1mb3fGuTQVyWxX0kZH4cf8N20BvSEwNjpMsZaudvAjh8
- 官方示例代码：https://github.com/novitalabs/Novita-CollabHub/tree/main/examples/agent-artifacts-hosting
- PPIO LLM API（OpenAI 兼容）：https://api.ppinfra.com/v3/openai

---

## 给 Claude Code 的第一个任务

> 我们现在已经有了 NOVITA_API_KEY。
> 
> **任务**：在本地跑通 snake-game-static 的完整部署流程，验证 SDK 可用。
> 按照上面"今晚第一步"的步骤操作，碰到报错一起 debug。
> 跑通后，开始搭 template/ 目录里的模型测试页（纯 HTML）。
