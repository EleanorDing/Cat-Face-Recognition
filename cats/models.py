from django.db import models
import pickle
from django.db.models.signals import post_save
from django.dispatch import receiver
import json


class CatProfile(models.Model):
    """新增：猫的全局档案"""
    name = models.CharField(max_length=30, unique=True)
    summary = models.CharField(max_length=20, blank=True)
    radar = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if isinstance(self.radar, dict):
            # 禁用ASCII转义，直接存储中文
            self.radar = json.dumps(self.radar,
                                         ensure_ascii=False,
                                         separators=(',', ':'))
        super().save(*args, **kwargs)


class CatImage(models.Model):
    image = models.ImageField(upload_to='cat_images/')
    comment = models.TextField(blank=True, null=True)
    name = models.CharField(max_length =30, blank =True, null=True)

    # 增加特征存储字段
    cat_features = models.BinaryField(blank=True, null=True)  # 存储猫特征的二进制数据
    bg_features = models.BinaryField(blank=True, null=True)   # 存储背景特征的二进制数据

    def set_features(self, cat_feat, bg_feat):
        self.cat_features = pickle.dumps(cat_feat)
        self.bg_features = pickle.dumps(bg_feat)

    def get_cat_features(self):
        return pickle.loads(self.cat_features) if self.cat_features else None

    def get_bg_features(self):
        return pickle.loads(self.bg_features) if self.bg_features else None

    # 增加总体评价和雷达图
    summary = models.CharField(max_length =20, blank =True, null=True)
    radar = models.TextField(blank=True, null=True)
    profile = models.ForeignKey(CatProfile, on_delete=models.SET_NULL, null=True, blank=True)

    def update_profile(self):
        """更新或创建关联的全局档案"""
        if not self.name:  # 无名猫不处理
            self.profile = None
            self.save()
            return

        # 获取或创建档案
        profile, created = CatProfile.objects.get_or_create(name=self.name)

        # 收集所有同名猫的评论
        all_comments = list(CatImage.objects.filter(name=self.name)
                            .exclude(comment__isnull=True)
                            .values_list('comment', flat=True))

        # 调用大模型生成新数据
        from .spark_utils import generate_summary_and_radar
        summary, radar = generate_summary_and_radar(all_comments)

        # 更新全局档案
        profile.summary = summary
        profile.radar = json.dumps(radar)
        profile.save()

        # 关联当前记录
        self.profile = profile
        self.save()


@receiver(post_save, sender=CatImage)
def link_profile(sender, instance, **kwargs):
    """自动关联档案信号"""
    if kwargs.get('created'):
        instance.update_profile()


