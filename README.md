# CatBook：猫咪图片相似度检索与评价平台

CatBook 是一个面向校园猫咪信息收集的毕业设计项目。用户上传猫咪照片，可选填名称和评论；系统提取图像特征，与已有照片比较并展示最相似的 10 张图片。对于有名称的猫咪，系统还会汇总同名记录的评论，调用讯飞星火 Spark Lite 生成简短评价和五维雷达图。

> 项目定位是图片相似度检索和评论分析。相似度分数不能单独证明两张照片属于同一只猫，也不能作为猫咪行为或安全性的可靠判断。

## 功能与技术

| 功能 | 当前实现 |
| --- | --- |
| 图片上传 | Django 表单保存图片、名称和评论；名称与评论可留空 |
| 图像处理 | DeepLabV3-ResNet50 分割主体与背景，MobileNetV3-Small 提取特征 |
| 相似图片检索 | 对主体和背景特征分别计算余弦相似度，按 80% / 20% 加权排序，展示前 10 条 |
| 猫咪评价 | 汇总同名猫咪的评论，由 Spark Lite 生成简评和「外貌、性格、活跃度、亲和力、特别之处」五维评分 |
| 可视化 | 结果页用 ECharts 绘制雷达图，支持查看完整评论 |

后端使用 Python 3.13、Django 5.1.5、PyTorch 2.6.0、Torchvision 0.21.0；数据库为 PostgreSQL，服务通过 Docker Compose 启动。前端是 Django 模板、CSS 和 JavaScript。版本以 [`requirements.txt`](requirements.txt) 为准。

## 快速开始

需要 Docker 和 Docker Compose，以及下载 PyTorch 预训练模型权重的网络连接。雷达图所用的 ECharts 从 CDN 加载，查看图表时也需要网络连接。

1. 复制配置模板：Windows PowerShell 运行 `Copy-Item .env.example .env`；macOS/Linux 运行 `cp .env.example .env`。
2. 编辑 `.env`，设置随机的 `DJANGO_SECRET_KEY`，并填入你自己的 `SPARK_APP_ID`、`SPARK_API_KEY`、`SPARK_API_SECRET`。保留模板中的 PostgreSQL 参数即可使用当前 Compose 配置。不要提交 `.env`。
3. 在项目根目录执行：

   ```bash
   docker compose up -d --build
   docker compose exec web python manage.py migrate
   ```

4. 打开 [http://localhost:8000/cats/upload/](http://localhost:8000/cats/upload/) 上传图片。管理后台位于 [http://localhost:8000/admin/](http://localhost:8000/admin/)；如需后台账户，可运行 `docker compose exec web python manage.py createsuperuser`。

首次启动时，Torchvision 可能下载 DeepLabV3 和 MobileNetV3 的预训练权重，因此启动时间和镜像体积会增加。上传有名称的猫咪时会调用 Spark API；没有配置 Spark 凭证时，这部分功能无法运行。

## 导入示例数据

仓库中的 `data/cat_dataset_new.csv` 与 `data/images/` 可用于建立初始图片库。完成数据库迁移后，按需运行：

```bash
docker compose exec web python import_dataset.py
```

导入脚本会逐张分割图片、提取特征并写入数据库；同名猫咪档案也会触发 Spark 分析。这个过程可能耗时，并产生大量 API 请求。脚本没有去重处理，重复运行会重复导入记录。没有导入数据时，仍可上传图片，但首次上传不会出现相似图片结果。

## 项目结构

```text
cat_face_recognition/  Django 配置与路由
cats/                  上传、图像处理、相似度检索及评价逻辑
templates/cats/        上传页和结果页模板
static/                页面样式、脚本和图片
data/                  示例 CSV 与猫咪图片
import_dataset.py      示例数据导入脚本
Dockerfile             Web 服务镜像
docker-compose.yml     Web 与 PostgreSQL 服务
```

运行产生的 `.env`、数据库文件、媒体文件和收集后的静态文件已列入 `.gitignore`。部署配置目前用于本地开发，`DEBUG=True`，并使用 Django 开发服务器；公开部署前应补齐生产环境的安全配置和服务方式。
