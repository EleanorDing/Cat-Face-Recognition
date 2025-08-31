from django.shortcuts import render
from .forms import CatImageForm
from .models import CatImage
import cv2
import numpy as np

# 优化
from PIL import Image
import torchvision.transforms as transforms
from torchvision.models.segmentation import deeplabv3_resnet50
from torchvision.models import mobilenet_v3_small
import torch


# ----------------------全局模型初始化-------------------------
# 分割模型（DeepLabV3）
SEG_MODEL = deeplabv3_resnet50(pretrained=True)
SEG_MODEL.eval()

# 猫脸特征提取模型（MobileNetV3）
CAT_FEAT_MODEL = mobilenet_v3_small(pretrained=True)
CAT_FEAT_MODEL.classifier = torch.nn.Identity()  # 移除分类层
CAT_FEAT_MODEL.eval()

# 背景特征提取模型（Places365舍弃 听说挺好用的但用不起来 能用起来的话可以试试）
#PLACES_MODEL = torch.hub.load('CSAILVision/places365', 'resnet50_places365', pretrained=True)
#PLACES_MODEL.eval()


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


# ---------------提取特征: MobileNetV3提取深度特征(识别的什么玩意/不知道改了什么但识别的还行)---------------------
def extract_features(cat_img):
    if cat_img is None:
        return np.array([])

    img_pil = Image.fromarray(cv2.cvtColor(cat_img, cv2.COLOR_BGR2RGB))
    input_tensor = CAT_FEAT_PREPROCESS(img_pil).unsqueeze(0)

    with torch.no_grad():
        features = CAT_FEAT_MODEL(input_tensor)[0].numpy()
    features = features.flatten()
    return features


# --------------------相似度计算函数-----------------------
def calculate_similarity(img1, img2):
    # 确保图像加载成功
    if img2 is None:
        raise ValueError("Image not loaded properly")

    if not img1.cat_features:
        img1_cat, img1_bg = segment_cat(img1.image.path)
        img1.set_features(
            extract_features(img1_cat),
            extract_features(img1_bg)
        )
        img1.save()

    # 获取特征数据
    new_cat_feat = img1.get_cat_features()
    new_bg_feat = img1.get_bg_features()
    exist_cat_feat = img2.get_cat_features()
    exist_bg_feat = img2.get_bg_features()

    # 维度->计算相似度
    def feature_similarity(new_feat, exit_feat):
        new_feat = new_feat.flatten()  # 展平为一维
        exit_feat = exit_feat.flatten()  # 展平为一维
        max_len = max(len(new_feat), len(exit_feat))
        new_feat = np.pad(new_feat, (0, max_len - len(new_feat)), 'constant')
        exit_feat = np.pad(exit_feat, (0, max_len - len(exit_feat)), 'constant')

        # 确保特征向量的维度一致
        if new_feat is None or exit_feat is None:
            return 0.0

        # 计算猫脸相似度（余弦相似度 计算个der）
        if new_feat.shape[0] != exit_feat.shape[0]:
            raise ValueError(f'Feature size mismatch:{new_feat.shape}, {exit_feat.shape}')
        else:
            feat_sim = np.dot(new_feat, exit_feat) / (
                    np.linalg.norm(new_feat) * np.linalg.norm(exit_feat)
            )
        return feat_sim

    cat_sim = feature_similarity(new_cat_feat, exist_cat_feat)
    bg_sim = feature_similarity(new_bg_feat, exist_bg_feat)

    # 动态权重调整 麻烦，懒得搞了
    #cat_mask_area = np.sum(img1.get_cat_mask() > 0)  # 需在模型中存储mask
    #bg_complexity = np.std(new_bg_feat)  # 背景特征标准差衡量复杂度
    #alpha = 0.6 + 0.2 * (cat_mask_area / 50000) - 0.1 * bg_complexity
    #alpha = np.clip(alpha, 0.4, 0.8)
    #return round(alpha * cat_sim + (1 - alpha) * bg_sim, 3)

    return round(cat_sim * 0.8 + bg_sim * 0.2, 3)


# ----------------------上传图片并处理-----------------------------------
def cat_image_upload(request):
    if request.method == 'POST':
        form = CatImageForm(request.POST, request.FILES)
        if form.is_valid():
            new_image = form.save()
            # 手动触发档案更新
            new_image.save()  # 必须先保存才能获取ID
            new_image.update_profile()

            # 分割并提取特征
            cat_region, bg_region = segment_cat(new_image.image.path)
            # 存储特征到数据库
            new_image.set_features(
                cat_feat=extract_features(cat_region),
                bg_feat=extract_features(bg_region),
                #cat_mask=cv2.imencode('.png', cat_region)[1].tobytes()  # 存储mask用于权重计算
            )
            new_image.save()

            # 计算与数据库的相似度
            all_images = CatImage.objects.exclude(id=new_image.id)
            similarities = []

            for img in all_images:
                # 深度特征相似度（80%深度特征 + 20%背景特征）
                feat_sim = calculate_similarity(new_image, img)
                similarities.append((img, feat_sim))

            similarities.sort(key=lambda x: x[1], reverse=True)

            return render(request, 'cats/upload_result.html', {
                'form': form,
                'similarities': similarities[:10],
            })
    else:
        form = CatImageForm()
    return render(request, 'cats/upload.html', {'form': form})
