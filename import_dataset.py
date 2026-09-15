import os
import django

# ----------------------初始化 Django 环境----------------------
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cat_face_recognition.settings')  # 替换你的 Django 项目名
django.setup()

import pandas as pd
import cv2
import numpy as np
from PIL import Image
import torch
from torchvision.transforms import transforms
from django.core.files import File
from cats.models import CatImage  # 替换成你的 Django app 名称
from torchvision.models.segmentation import deeplabv3_resnet50
from torchvision.models import mobilenet_v3_small


# ----------------------全局模型初始化-------------------------
# 分割模型（DeepLabV3）
SEG_MODEL = deeplabv3_resnet50(pretrained=True)
SEG_MODEL.eval()

# 猫脸特征提取模型（MobileNetV3）
CAT_FEAT_MODEL = mobilenet_v3_small(pretrained=True)
CAT_FEAT_MODEL.classifier = torch.nn.Identity()  # 移除分类层
CAT_FEAT_MODEL.eval()

# -------------------- 图像预处理定义 --------------------
SEG_PREPROCESS = transforms.Compose([
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

CAT_FEAT_PREPROCESS = transforms.Compose([
    transforms.Resize(256),
    transforms.CenterCrop(224),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

# ------------------------分割猫和背景------------------------
def segment_cat(img_path):
    img = Image.open(img_path).convert("RGB")
    input_tensor = SEG_PREPROCESS(img).unsqueeze(0)

    with torch.no_grad():
        output = SEG_MODEL(input_tensor)['out'][0]
    mask = output.argmax(0).byte().cpu().numpy()
    # 提取最大连通区域
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    if num_labels < 2:
        return None, None  # 分割失败
    largest_label = np.argmax(stats[1:, cv2.CC_STAT_AREA]) + 1
    refined_mask = (labels == largest_label).astype(np.uint8) * 255
    # 提取猫和背景
    img_np = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    cat_region = cv2.bitwise_and(img_np, img_np, mask=refined_mask)
    background = cv2.bitwise_and(img_np, img_np, mask=~refined_mask)
    return cat_region, background


# ---------------提取特征: MobileNetV3提取深度特征---------------------
def extract_features(cat_img):
    if cat_img is None:
        return np.array([])

    img_pil = Image.fromarray(cv2.cvtColor(cat_img, cv2.COLOR_BGR2RGB))
    input_tensor = CAT_FEAT_PREPROCESS(img_pil).unsqueeze(0)

    with torch.no_grad():
        features = CAT_FEAT_MODEL(input_tensor)[0].numpy()
    features = features.flatten()
    return features


# ----------------------导入 CSV 数据----------------------
CSV_PATH = "/app/data/cat_dataset_new.csv"
df = pd.read_csv(CSV_PATH)

for index, row in df.iterrows():
    image_path = os.path.join("/app/data", row['image_path'])
    name = row['cat_name'] if 'cat_name' in row else ''
    comment = row['comment'] if 'comment' in row else ''

    if not os.path.exists(image_path):
        print(f"文件不存在: {image_path}")
        continue

    try:
        # 读取图像并进行分割
        cat_region, bg_region = segment_cat(image_path)

        if cat_region is None:
            print(f"分割失败，跳过: {image_path}")
            continue

        # 提取特征
        cat_feat = extract_features(cat_region)
        bg_feat = extract_features(bg_region)

        # 创建数据库对象
        with open(image_path, 'rb') as f:
            cat_image = CatImage(
                image=File(f, name=os.path.basename(image_path)),
                name=name,
                comment=comment
            )
            cat_image.set_features(cat_feat, bg_feat)
            cat_image.save()

        print(f"成功导入: {image_path}")

    except Exception as e:
        print(f"导入失败: {image_path}，错误: {e}")

print("数据导入完成！")
