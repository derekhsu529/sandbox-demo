FROM python:3.11-slim

WORKDIR /app

# 安装 requests（用阿里云源）
RUN pip install --no-cache-dir requests \
    --index-url https://mirrors.aliyun.com/pypi/simple/

# 复制项目文件
COPY demo_server.py .
COPY demo_live/ ./demo_live/
COPY fallback/ ./fallback/

EXPOSE 18898

CMD ["python3", "demo_server.py"]
