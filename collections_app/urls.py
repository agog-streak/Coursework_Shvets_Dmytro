from django.urls import path
from . import views

urlpatterns = [
    path('saved/', views.saved_posts, name='saved_posts'),
    path('saved/toggle/<int:pk>/', views.toggle_saved_post,
         name='toggle_saved_post'),

    path('collections/', views.collection_list, name='collection_list'),
    path('collections/create/', views.collection_create,
         name='collection_create'),
    path('collections/<int:pk>/', views.collection_detail,
         name='collection_detail'),
    path('collections/<int:pk>/edit/', views.collection_edit,
         name='collection_edit'),
    path('collections/<int:pk>/delete/', views.collection_delete,
         name='collection_delete'),

    path('collections/add/<int:pk>/', views.add_post_to_collection,
         name='add_post_to_collection'),

    path(
        'collections/<int:collection_pk>/remove/<int:post_pk>/',
        views.remove_post_from_collection,
        name='remove_post_from_collection'
    ),
]