from decimal import Decimal
from django.test import Client, TestCase
from django.urls import reverse

from .models import Category, Coupon, DeliveryZone, Order, Product, ProductVariant, Customer, Address


class StoreTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Create category
        self.category = Category.objects.create(
            name="Capsule Test",
            slug="capsule-test",
            description="Description capsule test",
            is_active=True,
        )

        # Create products
        self.product1 = Product.objects.create(
            category=self.category,
            name="Chemise Oxford",
            slug="chemise-oxford",
            description="Chemise en coton peigné",
            price=Decimal("400.00"),
            is_active=True,
            is_featured=True,
            is_new=True,
        )
        self.variant1 = ProductVariant.objects.create(
            product=self.product1,
            size="M",
            color="Blanc",
            stock=10,
            is_active=True,
        )
        self.variant1_l = ProductVariant.objects.create(
            product=self.product1,
            size="L",
            color="Blanc",
            stock=0,  # Rupture
            is_active=True,
        )

        self.product2 = Product.objects.create(
            category=self.category,
            name="Pantalon Chino",
            slug="pantalon-chino",
            description="Chino élégant",
            price=Decimal("600.00"),
            is_active=True,
            is_featured=False,
            is_new=True,
        )
        self.variant2 = ProductVariant.objects.create(
            product=self.product2,
            size="32",
            color="Beige",
            stock=5,
            is_active=True,
        )

        # Delivery zones: Casablanca 15 DH & Autre 40 DH
        self.zone_casa = DeliveryZone.objects.create(
            name="Casablanca",
            price=Decimal("15.00"),
            is_active=True,
        )
        self.zone_autre = DeliveryZone.objects.create(
            name="Autre",
            price=Decimal("40.00"),
            is_active=True,
        )

        # Coupons
        self.coupon_percent = Coupon.objects.create(
            code="REMISE10",
            discount_percent=10,
            min_order_amount=Decimal("300.00"),
            is_active=True,
        )
        self.coupon_fixed = Coupon.objects.create(
            code="FIXE50",
            discount_fixed=Decimal("50.00"),
            min_order_amount=Decimal("400.00"),
            is_active=True,
        )

    def test_home_page_renders(self):
        response = self.client.get(reverse("artheaory:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ar-theory")
        self.assertContains(response, "Chemise Oxford")
        # Ensure zero WhatsApp
        self.assertNotContains(response, "wa.me")
        self.assertNotContains(response, "WhatsApp")

    def test_language_switch_fr_and_ar(self):
        # Switch to Arabic
        response = self.client.get(
            reverse("artheaory:change_language", kwargs={"lang_code": "ar"}),
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.session.get("django_language"), "ar")

        # Check Arabic content on home page
        response_home = self.client.get(reverse("artheaory:home"))
        self.assertContains(response_home, 'dir="rtl"')
        self.assertContains(response_home, "الرئيسية")
        self.assertContains(response_home, "السلة")

        # Switch back to French
        response_fr = self.client.get(
            reverse("artheaory:change_language", kwargs={"lang_code": "fr"}),
            follow=True,
        )
        self.assertEqual(response_fr.status_code, 200)
        self.assertEqual(self.client.session.get("django_language"), "fr")
        response_home_fr = self.client.get(reverse("artheaory:home"))
        self.assertContains(response_home_fr, 'dir="ltr"')
        self.assertContains(response_home_fr, "Accueil")

    def test_shop_page_filtering_and_sorting(self):
        response = self.client.get(reverse("artheaory:shop"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chemise Oxford")
        self.assertContains(response, "Pantalon Chino")

        # Sort price asc
        response_sort = self.client.get(reverse("artheaory:shop") + "?sort=price_asc")
        self.assertEqual(response_sort.status_code, 200)
        products = list(response_sort.context["products"])
        self.assertEqual(products[0].price, Decimal("400.00"))
        self.assertEqual(products[1].price, Decimal("600.00"))

        # Sort price desc
        response_desc = self.client.get(reverse("artheaory:shop") + "?sort=price_desc")
        self.assertEqual(response_desc.status_code, 200)
        products_desc = list(response_desc.context["products"])
        self.assertEqual(products_desc[0].price, Decimal("600.00"))
        self.assertEqual(products_desc[1].price, Decimal("400.00"))

        # Filter by search
        response_q = self.client.get(reverse("artheaory:shop") + "?q=Oxford")
        self.assertEqual(response_q.status_code, 200)
        self.assertEqual(len(response_q.context["products"]), 1)

    def test_product_detail_and_no_whatsapp(self):
        response = self.client.get(reverse("artheaory:product_detail", kwargs={"slug": self.product1.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chemise Oxford")
        self.assertContains(response, "MAD")
        self.assertNotIn("whatsapp_order_url", response.context)
        self.assertNotContains(response, "wa.me")
        self.assertNotContains(response, "btn-whatsapp")

    def test_cart_add_and_delivery_zones_pricing(self):
        # Add product1 to cart
        response = self.client.post(
            reverse("artheaory:add_to_cart"),
            {"variant_id": self.variant1.id, "quantity": 1},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)

        # Select Casablanca zone (15 MAD)
        self.client.post(
            reverse("artheaory:select_delivery_zone"),
            {"delivery_zone_id": self.zone_casa.id},
            follow=True,
        )
        response_cart_casa = self.client.get(reverse("artheaory:cart"))
        self.assertEqual(response_cart_casa.context["delivery_fee"], Decimal("15.00"))
        self.assertEqual(response_cart_casa.context["total"], Decimal("415.00"))

        # Select Autre zone (40 MAD)
        self.client.post(
            reverse("artheaory:select_delivery_zone"),
            {"delivery_zone_id": self.zone_autre.id},
            follow=True,
        )
        response_cart_autre = self.client.get(reverse("artheaory:cart"))
        self.assertEqual(response_cart_autre.context["delivery_fee"], Decimal("40.00"))
        self.assertEqual(response_cart_autre.context["total"], Decimal("440.00"))

    def test_coupon_application_and_discount(self):
        # Add 1 item = 400 MAD
        self.client.post(
            reverse("artheaory:add_to_cart"),
            {"variant_id": self.variant1.id, "quantity": 1},
            follow=True,
        )

        # Apply valid coupon REMISE10 (10% on 400 = 40 MAD)
        response_coupon = self.client.post(
            reverse("artheaory:apply_coupon"),
            {"coupon_code": "REMISE10"},
            follow=True,
        )
        self.assertEqual(response_coupon.status_code, 200)
        self.assertEqual(self.client.session.get("coupon_code"), "REMISE10")

        response_cart = self.client.get(reverse("artheaory:cart"))
        self.assertEqual(response_cart.context["discount_amount"], Decimal("40.00"))
        self.assertEqual(response_cart.context["subtotal_after_discount"], Decimal("360.00"))

        # Remove coupon
        self.client.post(reverse("artheaory:remove_coupon"), follow=True)
        self.assertNotIn("coupon_code", self.client.session)

    def test_checkout_validation_for_autre_city(self):
        # Add item to cart
        self.client.post(
            reverse("artheaory:add_to_cart"),
            {"variant_id": self.variant1.id, "quantity": 1},
            follow=True,
        )

        # Try to checkout with Autre zone but empty city -> Should fail with error
        bad_order_data = {
            "first_name": "Karim",
            "last_name": "Bennani",
            "phone": "0661234567",
            "address": "Rue 10",
            "city": "",
            "delivery_zone_id": self.zone_autre.id,
            "payment_method": "COD",
        }
        res_fail = self.client.post(reverse("artheaory:checkout"), bad_order_data)
        self.assertContains(res_fail, "Veuillez obligatoirement préciser le nom de votre ville")

        # Try with city="Autre" -> Should also fail
        bad_order_data["city"] = "Autre"
        res_fail2 = self.client.post(reverse("artheaory:checkout"), bad_order_data)
        self.assertContains(res_fail2, "Veuillez obligatoirement préciser le nom de votre ville")

        # Now provide real city: "Rabat" -> Should succeed
        bad_order_data["city"] = "Rabat"
        res_ok = self.client.post(reverse("artheaory:checkout"), bad_order_data, follow=True)
        self.assertEqual(res_ok.status_code, 200)
        order = Order.objects.filter(customer__first_name="Karim").first()
        self.assertIsNotNone(order)
        self.assertEqual(order.address.city, "Rabat")
        self.assertEqual(order.delivery_fee, Decimal("40.00"))
        # 400 + 40 = 440 MAD
        self.assertEqual(order.total, Decimal("440.00"))

    def test_complete_checkout_casablanca_order(self):
        # Add item to cart
        self.client.post(
            reverse("artheaory:add_to_cart"),
            {"variant_id": self.variant1.id, "quantity": 1},
            follow=True,
        )

        # Apply coupon FIXE50 (-50 MAD on 400 = 350 MAD)
        self.client.post(
            reverse("artheaory:apply_coupon"),
            {"coupon_code": "FIXE50"},
            follow=True,
        )

        # Post order to checkout with Casablanca zone (15 MAD)
        initial_stock = self.variant1.stock
        order_data = {
            "first_name": "Youssef",
            "last_name": "Alaoui",
            "phone": "0661234567",
            "email": "youssef@example.com",
            "address": "12 Boulevard Zerktouni",
            "city": "",  # Blank -> Defaults automatically to Casablanca for Casablanca zone
            "postal_code": "20000",
            "notes": "Sonner à l'interphone",
            "delivery_zone_id": self.zone_casa.id,
            "payment_method": "COD",
        }

        response = self.client.post(reverse("artheaory:checkout"), order_data, follow=True)
        self.assertEqual(response.status_code, 200)

        # Verify order created in DB
        order = Order.objects.filter(customer__first_name="Youssef").first()
        self.assertIsNotNone(order)
        self.assertEqual(order.status, Order.Status.PENDING)
        self.assertEqual(order.discount_amount, Decimal("50.00"))
        self.assertEqual(order.coupon_code, "FIXE50")
        self.assertEqual(order.address.city, "Casablanca")
        # Delivery fee for Casablanca = 15 MAD
        # Total = 400 - 50 + 15 = 365.00 MAD
        self.assertEqual(order.total, Decimal("365.00"))

        # Stock decremented
        self.variant1.refresh_from_db()
        self.assertEqual(self.variant1.stock, initial_stock - 1)

        # Cart cleared
        self.assertEqual(self.client.session.get("cart"), {})

    def test_order_tracking_view(self):
        cust = Customer.objects.create(first_name="Amine", last_name="Tazi", phone="0677889900")
        addr = Address.objects.create(customer=cust, address="Rabat Centre", city="Rabat")
        order = Order.objects.create(
            customer=cust,
            address=addr,
            delivery_zone=self.zone_casa,
            total=Decimal("415.00"),
            status=Order.Status.CONFIRMED,
        )

        # Query order tracking
        tracking_url = reverse("artheaory:order_tracking") + f"?order_id={order.id}&phone=0677889900"
        response = self.client.get(tracking_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["order"], order)
        self.assertEqual(order.status_step, 2)
        self.assertContains(response, "Confirmée")
        # Verify no WhatsApp
        self.assertNotContains(response, "wa.me")

    def test_wishlist_page_renders(self):
        response = self.client.get(reverse("artheaory:wishlist"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Coups de Cœur")


class OrderPrivacyTests(TestCase):
    """Les commandes contiennent nom, téléphone et adresse : elles ne doivent pas être publiques."""

    def setUp(self):
        zone = DeliveryZone.objects.create(name="Casablanca", price=Decimal("15.00"), is_active=True)
        customer = Customer.objects.create(first_name="Amine", last_name="Tazi", phone="0677889900")
        address = Address.objects.create(customer=customer, address="Rabat Centre", city="Rabat")
        self.order = Order.objects.create(
            customer=customer, address=address, delivery_zone=zone, total=Decimal("415.00"),
        )

    def test_confirmation_page_is_not_readable_by_strangers(self):
        url = reverse("artheaory:order_success", args=[self.order.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)          # renvoyé vers le suivi
        self.assertNotContains(self.client.get(url, follow=True), "Rabat Centre")

    def test_confirmation_page_is_readable_by_the_buyer(self):
        session = self.client.session
        session["last_order_id"] = self.order.id
        session.save()
        response = self.client.get(reverse("artheaory:order_success", args=[self.order.id]))
        self.assertEqual(response.status_code, 200)

    def test_tracking_rejects_garbage_phone(self):
        url = reverse("artheaory:order_tracking")
        for bad_phone in ("abc", "7", "0600000000"):
            response = self.client.get(url, {"order_id": self.order.id, "phone": bad_phone})
            self.assertIsNone(response.context["order"], bad_phone)

    def test_tracking_accepts_international_format(self):
        response = self.client.get(
            reverse("artheaory:order_tracking"),
            {"order_id": self.order.id, "phone": "+212 677-889900"},
        )
        self.assertEqual(response.context["order"], self.order)
