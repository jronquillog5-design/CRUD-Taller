from django.urls import path
from . import views

app_name = 'cobros'
urlpatterns = [
    path('', views.factura_pendiente_list, name='factura_pendiente_list'),
    path('export/<str:fmt>/', views.FacturaPendienteExportView.as_view(), name='factura_pendiente_export'),
    path('<int:factura_pk>/pagar/', views.cobro_create, name='cobro_create'),
    path('<int:factura_pk>/historial/', views.cobro_historial, name='cobro_historial'),
    path('<int:factura_pk>/historial/export/<str:fmt>/', views.CobroExportView.as_view(), name='cobro_export'),
    path('pago/<int:pk>/editar/', views.cobro_update, name='cobro_update'),
    path('pago/<int:pk>/eliminar/', views.cobro_delete, name='cobro_delete'),
]
