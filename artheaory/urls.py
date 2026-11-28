from django.urls import path
from . import views

app_name = "artheaory"

urlpatterns = [
    path("", views.home, name="home"),
    path("boutique/", views.shop, name="shop"),
    path("panier/", views.cart, name="cart"),
    path("panier/ajouter/", views.add_to_cart, name="add_to_cart"),
    path("panier/modifier/", views.update_cart, name="update_cart"),
    path("panier/supprimer/", views.remove_from_cart, name="remove_from_cart"),
    path("panier/livraison/", views.select_delivery_zone, name="select_delivery_zone"),
    path("panier/coupon/appliquer/", views.apply_coupon, name="apply_coupon"),
    path("panier/coupon/retirer/", views.remove_coupon, name="remove_coupon"),
    path("commande/", views.checkout, name="checkout"),
    path("commande/confirmation/<int:order_id>/", views.order_success, name="order_success"),
    path("acheter-maintenant/<int:variant_id>/", views.buy_now, name="buy_now"),
    path("suivi/", views.order_tracking, name="order_tracking"),
    path("favoris/", views.wishlist, name="wishlist"),
    path("produit/<slug:slug>/", views.product_detail, name="product_detail"),
    path("changer-langue/<str:lang_code>/", views.change_language, name="change_language"),
]

