FROM debian:latest
# 使用官方Python镜像
FROM dockerproxy.com/library/python:3.13-slim

# 安装依赖
RUN apt-get update && apt-get install -y gcc libpq-dev
RUN apt-get update && apt-get install -y libgl1 libglib2.0-0


# 设置工作目录
WORKDIR /app
# 复制依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

# 拷贝全部代码
COPY . .
# 静态文件收集
RUN python manage.py collectstatic --noinput
# 开放端口
EXPOSE 8000
# 启动命令
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

