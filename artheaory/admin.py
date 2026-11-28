from django.contrib import admin
from .models import (
    Category,
    Product,
    ProductVariant,
    Customer,
    Address,
    Order,
    OrderItem,
    DeliveryZone,
    Coupon,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    prepopulated_fields = {"slug": ("name",)}
    list_filter = ("is_active",)
    search_fields = ("name",)


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "price",
        "is_featured",
        "is_new",
        "is_active",
        "created_at",
    )
    prepopulated_fields = {"slug": ("name",)}
    list_filter = ("category", "is_featured", "is_new", "is_active")
    search_fields = ("name", "description")
    inlines = [ProductVariantInline]


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "phone", "email", "created_at")
    search_fields = ("first_name", "last_name", "phone", "email")


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("customer", "city", "address")
    list_filter = ("city",)
    search_fields = ("city", "address")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("unit_price",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer",
        "status",
        "payment_status",
        "delivery_zone",
        "coupon_code",
        "discount_amount",
        "total",
        "created_at",
    )
    list_filter = ("status", "payment_status", "delivery_zone", "created_at")
    search_fields = (
        "id",
        "customer__first_name",
        "customer__last_name",
        "customer__phone",
        "coupon_code",
    )
    inlines = [OrderItemInline]


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_percent", "discount_fixed", "min_order_amount", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("code",)


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ("product", "size", "color", "stock", "sku", "is_active")
    list_filter = ("size", "color", "is_active")
    search_fields = ("product__name", "sku")


@admin.register(DeliveryZone)
class DeliveryZoneAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "free_delivery_threshold", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
