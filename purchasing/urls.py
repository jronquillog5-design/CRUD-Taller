from django.urls import path
from . import views

app_name = 'purchasing'
urlpatterns = [
    path('', views.purchase_list, name='purchase_list'),
    path('create/', views.purchase_create, name='purchase_create'),
    path('export/<str:fmt>/', views.PurchaseExportView.as_view(), name='purchase_export'),
    path('report/', views.purchase_report, name='purchase_report'),
    path('report/export/<str:fmt>/', views.PurchaseReportExportView.as_view(), name='purchase_report_export'),
    path('<int:pk>/', views.purchase_detail, name='purchase_detail'),
    path('<int:pk>/delete/', views.purchase_delete, name='purchase_delete'),
]
