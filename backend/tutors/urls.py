from django.urls import include, path

urlpatterns = [
    path('', include('profiles.urls')),
    path('', include('posts.urls')),
    path('', include('interactions.urls')),
]
