from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.chat_view, name='home'),
    path('chat/', views.chat_view, name='chat_view'),
    path('expert/ticket/<int:ticket_id>/', views.expert_chat_view, name='expert_chat_view'),
    
    # APIs
    path('api/ask/', views.api_ask, name='api_ask'),
    path('api/notifications/', views.api_notifications, name='api_notifications'),
    path('api/expert_answer/', views.api_expert_answer, name='api_expert_answer'),
    path('api/expert_consult/', views.api_expert_consult, name='api_expert_consult'),
    path('api/contribute_knowledge/', views.api_contribute_knowledge, name='api_contribute_knowledge'),
    path('api/ticket/<int:ticket_id>/', views.api_ticket_detail, name='api_ticket_detail'),
    path('api/neo4j_preview/', views.api_neo4j_preview, name='api_neo4j_preview'),
    path('api/clear_chat_history/', views.api_clear_chat_history, name='api_clear_chat_history'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
