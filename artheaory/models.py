from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="categories/", blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products"
    )

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    description = models.TextField(blank=True)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))]
    )

    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_new = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def available_sizes(self):
        sizes = []
        for variant in self.variants.all():
            if variant.size not in sizes:
                sizes.append(variant.size)
        return sizes

    @property
    def in_stock(self):
        return any(v.stock > 0 for v in self.variants.all())


class ProductVariant(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants"
    )

    size = models.CharField(max_length=20)
    color = models.CharField(max_length=50)

    stock = models.PositiveIntegerField(default=0)

    sku = models.CharField(
        max_length=100,
        unique=True,
        blank=True,
        null=True,
    )

    @property
    def in_stock(self):
        return self.stock > 0

    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["product", "size", "color"],
                name="unique_product_size_color"
            )
        ]
        ordering = ["size", "color"]

    def __str__(self):
        return f"{self.product.name} - {self.color} - {self.size}"


class Customer(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)

    phone = models.CharField(max_length=30)

    email = models.EmailField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Address(models.Model):
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="addresses"
    )

    address = models.TextField()
    city = models.CharField(max_length=100)
    postal_code = models.CharField(
        max_length=20,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.city} - {self.address}"

class DeliveryZone(models.Model):
    name = models.CharField(max_length=100, unique=True)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))]
    )
    free_delivery_threshold = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal("0.00"))]
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["price", "name"]

    @property
    def display_name_ar(self):
        if self.name.lower() == "casablanca":
            return "الدار البيضاء"
        elif self.name.lower() in ["autre", "autre ville"]:
            return "باقي المدن"
        return self.name

    def get_display_name(self, lang="fr"):
        if lang == "ar":
            return self.display_name_ar
        return self.name

    def __str__(self):
        return self.name


class Coupon(models.Model):
    code = models.CharField(max_length=50, unique=True)
    discount_percent = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Pourcentage de réduction (ex: 10 pour 10%)"
    )
    discount_fixed = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Montant fixe de réduction en MAD"
    )
    min_order_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Montant minimum d'achats pour appliquer le code"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        if self.discount_percent > 0:
            return f"{self.code} (-{self.discount_percent}%)"
        return f"{self.code} (-{self.discount_fixed} MAD)"

    def calculate_discount(self, subtotal):
        if not self.is_active or subtotal < self.min_order_amount:
            return Decimal("0.00")
        discount = Decimal("0.00")
        if self.discount_percent > 0:
            discount += (subtotal * Decimal(self.discount_percent)) / Decimal(100)
        if self.discount_fixed > 0:
            discount += self.discount_fixed
        return min(discount, subtotal).quantize(Decimal("0.01"))


class Order(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "En attente"
        CONFIRMED = "CONFIRMED", "Confirmée"
        PREPARING = "PREPARING", "En préparation"
        SHIPPED = "SHIPPED", "En cours de livraison"
        DELIVERED = "DELIVERED", "Livrée"
        CANCELLED = "CANCELLED", "Annulée"
        RETURNED = "RETURNED", "Retournée"

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="orders"
    )

    address = models.ForeignKey(
        Address,
        on_delete=models.PROTECT,
        related_name="orders"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    class PaymentStatus(models.TextChoices):
        UNPAID = "UNPAID", "Non payé"
        PAID = "PAID", "Payé"

    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.UNPAID
    )
    class PaymentMethod(models.TextChoices):
        CASH_ON_DELIVERY = "COD", "Paiement à la livraison"

    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH_ON_DELIVERY
    )
    delivery_zone = models.ForeignKey(
        DeliveryZone,
        on_delete=models.PROTECT,
        related_name="orders",
        null=True,
        blank=True
    )
    delivery_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00")
    )

    coupon = models.ForeignKey(
        Coupon,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders"
    )
    coupon_code = models.CharField(max_length=50, blank=True, default="")
    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00")
    )

    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00")
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def items_subtotal(self):
        return sum((item.get_total() for item in self.items.all()), Decimal("0.00"))

    @property
    def status_step(self):
        # 1: PENDING, 2: CONFIRMED, 3: PREPARING, 4: SHIPPED, 5: DELIVERED, -1: CANCELLED/RETURNED
        steps = {
            self.Status.PENDING: 1,
            self.Status.CONFIRMED: 2,
            self.Status.PREPARING: 3,
            self.Status.SHIPPED: 4,
            self.Status.DELIVERED: 5,
            self.Status.CANCELLED: -1,
            self.Status.RETURNED: -1,
        }
        return steps.get(self.status, 1)

    def __str__(self):
        return f"Order #{self.id}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items"
    )

    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.PROTECT,
        related_name="order_items"
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    def get_total(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f"{self.variant} x {self.quantity}"
    
