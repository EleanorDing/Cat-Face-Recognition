from django import forms
from .models import CatImage

class CatImageForm(forms.ModelForm):
    class Meta:
        model = CatImage
        fields = ['image', 'comment','name']

    image = forms.ImageField(required=True)

    name = forms.CharField(max_length=30, required=False)  # 不强制填写猫的名称
    comment = forms.CharField(widget=forms.Textarea, required=False)  # 不强制填写评论
