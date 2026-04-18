from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = 'documents'

urlpatterns = [
    path('', views.home_redirect, name='home'),
    path('login/', views.BridgeLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('documents/create/', views.CreateDocumentHubView.as_view(), name='document-create-hub'),
    path('documents/list/', views.DocumentListView.as_view(), name='document-list'),
    path('documents/new/<str:kind>/', views.DocumentBuilderView.as_view(), name='document-new'),
    path('documents/<int:pk>/edit/', views.DocumentEditView.as_view(), name='document-edit'),
    path('documents/<int:pk>/archive/', views.DocumentArchiveView.as_view(), name='document-archive'),
    path('documents/<int:pk>/action/', views.DocumentActionView.as_view(), name='document-action'),
    path('documents/<int:pk>/send-email/', views.DocumentSendEmailView.as_view(), name='document-send-email'),
    path('documents/preview/', views.DocumentPreviewHtmlView.as_view(), name='document-preview'),
    path('documents/save/', views.DocumentSaveView.as_view(), name='document-save'),
    path('documents/<int:pk>/pdf/', views.DocumentPdfView.as_view(), name='pdf'),
    path('documents/<int:pk>/html/', views.DocumentDetailPreviewView.as_view(), name='document-html'),
    path('settings/company/', views.CompanyConfigUpdateView.as_view(), name='company-settings'),
]
