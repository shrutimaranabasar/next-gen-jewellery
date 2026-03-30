from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone




class NewUser(AbstractUser):
    USER_TYPE_CHOICES = (('admin', 'admin'), ('customer', 'customer'),)
    user_type = models.CharField(max_length=300, choices=USER_TYPE_CHOICES, default='customer')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=200)
    email = models.EmailField(max_length=100)
    phone = models.CharField(max_length=15)
    password = models.CharField(max_length=128)
    date_registered = models.DateTimeField(default=timezone.now) 
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.username




class Category(models.Model):
    category_name = models.CharField(max_length=100)
    category_description = models.TextField()
    category_image = models.ImageField(upload_to='category_images/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)



class ProductInfo(models.Model):
    category = models.ForeignKey('Category', on_delete=models.CASCADE)
    product_name = models.CharField(max_length=100)
    product_price = models.PositiveIntegerField()  
    product_mrp = models.PositiveIntegerField()   
    product_description = models.TextField()
    product_image = models.ImageField(upload_to='jewelry_images/', null=True, blank=True)
    product_weight = models.CharField(max_length=20)  # e.g., "15g" or "0.5oz"
    product_brand = models.CharField(max_length=50)
    material = models.CharField(max_length=50)  # e.g., "925 Sterling Silver", "18K Gold"
    gemstone_type = models.CharField(max_length=50, blank=True, null=True)  # e.g., "Diamond", "Sapphire"
    size = models.CharField(max_length=20, blank=True, null=True)  # e.g., "7 (US)", "16mm"
    quantity = models.IntegerField(default=0)
    IN_STOCK_CHOICES = [('In Stock', 'In Stock'), ('Out of Stock', 'Out of Stock')]
    stock = models.CharField(max_length=15, choices=IN_STOCK_CHOICES, default='In Stock')
    is_visible = models.BooleanField(default=True)  # Visibility control
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def update_stock_status(self):
        """Update stock status based on quantity."""
        self.stock = 'In Stock' if self.quantity > 0 else 'Out of Stock'
        self.save()
    
    def __str__(self):
        return self.product_name


class Wishlist(models.Model):
    user = models.ForeignKey(NewUser, on_delete=models.CASCADE)
    product = models.ForeignKey(ProductInfo, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')  # Prevent duplicate wishlist entries

    def __str__(self):
        return f"{self.user.username} - {self.product.product_name}"


  
class Cart(models.Model):
    user = models.ForeignKey(NewUser, on_delete=models.CASCADE)
    product = models.ForeignKey(ProductInfo, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    sub_total = models.PositiveIntegerField(default=0)
    total_price = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)







class Checkout(models.Model):
    user = models.ForeignKey(NewUser, on_delete=models.CASCADE)
    cart = models.ManyToManyField(Cart, related_name='checkout', blank=True)
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    email = models.EmailField()
    mobile_number = models.CharField(max_length=15)
    address = models.CharField(max_length=255)  # Single field for full address including pincode
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    PAYMENT_CHOICES = (
        ('Cash_on_delivery', 'Cash on Delivery'),
        ('Online_Payment', 'Online Payment'),
    )
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES)
    payment_status = models.CharField(max_length=20, default='Pending')
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Accepted', 'Accepted'),
        ('Packed', 'Packed'),
        ('On The Way', 'On The Way'),
        ('Delivered', 'Delivered'),
    )
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='Pending')
    payment_id = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order {self.id} - {self.user.username}"
    
    

class CheckoutItem(models.Model):
    checkout = models.ForeignKey('Checkout', on_delete=models.CASCADE, related_name='items')
    product_name = models.CharField(max_length=255)
    product_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    product_image = models.ImageField(upload_to='product_images/', null=True, blank=True)  
 

class ProductReview(models.Model):
    product = models.ForeignKey(ProductInfo, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(NewUser, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    content = models.TextField()
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.product.product_name} - {self.rating} Stars"
    
class Contact(models.Model):
    user = models.ForeignKey(NewUser, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()

