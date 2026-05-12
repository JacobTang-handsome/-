from django.urls import path

from .views import FileConfirmView, UploadCredentialView


urlpatterns = [
    path("credential/", UploadCredentialView.as_view(), name="upload-credential"),
    path("confirm/", FileConfirmView.as_view(), name="upload-confirm"),
]

