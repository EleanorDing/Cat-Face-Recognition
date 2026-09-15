from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.cat_image_upload, name='cat_image_upload'),
]
