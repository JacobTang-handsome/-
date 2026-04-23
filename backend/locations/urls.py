from django.urls import path

from .views import LocationSearchView, ReverseGeocodeView


urlpatterns = [
    path("locations/reverse-geocode/", ReverseGeocodeView.as_view(), name="location-reverse-geocode"),
    path("locations/search/", LocationSearchView.as_view(), name="location-search"),
]

