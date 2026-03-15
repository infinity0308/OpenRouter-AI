from django.urls import path

from . import views
 
urlpatterns = [
    path('', views.index, name='index'),
    path('new/', views.new_conversation, name='new_conversation'),
    path('c/<uuid:conv_id>/', views.conversation, name='conversation'),
    path('c/<uuid:conv_id>/send/', views.send_message, name='send_message'),
    path('c/<uuid:conv_id>/delete/', views.delete_conversation, name='delete_conversation'),
    path('c/<uuid:conv_id>/rename/', views.rename_conversation, name='rename_conversation'),
    path('settings/', views.settings_page, name='settings'),
]
 