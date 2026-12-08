from django.urls import path

from . import views

app_name = "cart"

urlpatterns = [
    path("", views.CartView.as_view(), name="cart"),
    path("add/<int:pk>/", views.AddToCartView.as_view(), name="add"),
    path("decrement/<int:pk>/", views.DecrementCartView.as_view(), name="decrement"),
    path("set/<int:pk>/", views.SetCartQuantityView.as_view(), name="set"),
    path("update/<int:pk>/", views.UpdateCartItemView.as_view(), name="update"),
    path("remove/<int:pk>/", views.RemoveCartItemView.as_view(), name="remove"),
]
