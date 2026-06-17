from django.urls import path
from . import views

urlpatterns = [
    path('', views.home),
    path('reserve/<int:item_id>/', views.reserve),
    path('reservations/', views.reservation_list),
    path('delete/<int:reservation_id>/', views.delete_reservation),
    path('login/', views.user_login),
    path('logout/', views.user_logout),
    path('register/', views.register),
    path('dashboard/', views.dashboard),
    path('profile/', views.profile),
    path('valider/<int:reservation_id>/', views.valider_reservation),
    path('refuser/<int:reservation_id>/', views.refuser_reservation),
    path('payer/<int:reservation_id>/', views.payer_reservation),
    path('confirmer/<int:reservation_id>/', views.confirmer_paiement),
    path('cloturer/<int:reservation_id>/', views.cloturer_reservation),
    path('item/<int:item_id>/', views.item_detail),
    path('add-item/', views.add_item),
    path('marquer-lu/<int:notif_id>/', views.marquer_lu),
    path('chatbot/', views.chatbot),
    path('contact/', views.contact),
    path('repondre/<int:message_id>/', views.repondre_message),
]
