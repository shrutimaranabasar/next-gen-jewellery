from rest_framework import serializers
from django.utils import timezone
from .models import Cart, Category, Checkout, CheckoutItem, NewUser, ProductInfo, ProductReview, Wishlist


# User Serializer
class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"

    class Meta:
        model = NewUser
        fields = ['id', 'username', 'full_name', 'first_name', 'last_name', 'email', 'phone', 'user_type', 'date_registered', 'updated_at']


# Category Serializer
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'category_name', 'category_description', 'category_image', 'created_at', 'updated_at']


# ProductInfo Serializer
class ProductInfoSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all(), source='category', write_only=True)

    class Meta:
        model = ProductInfo
        fields = [
            'id', 'category', 'category_id', 'product_name', 'product_price', 'product_mrp',
            'product_description', 'product_image', 'product_weight', 'product_brand',
            'material', 'gemstone_type', 'size', 'quantity', 'stock', 'is_visible',
            'created_at', 'updated_at'
        ]


# Wishlist Serializer
class WishlistSerializer(serializers.ModelSerializer):
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())
    product = ProductInfoSerializer(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=ProductInfo.objects.all(), 
        source='product', 
        write_only=True
    )

    class Meta:
        model = Wishlist
        fields = ['id', 'user', 'product', 'product_id', 'created_at']
        read_only_fields = ['id', 'created_at'] # User is now set by HiddenField

    def create(self, validated_data):
        # CurrentUserDefault already puts 'user' into validated_data.
        # No need to explicitly pop 'user_id' or assign request.user here.
        
        product_instance = validated_data['product'] # This is already the product instance due to source='product'
        user_instance = validated_data['user'] # This is the user instance from CurrentUserDefault

        # Prevent duplicate wishlist entries using get_or_create
        wishlist_item, created = Wishlist.objects.get_or_create(
            user=user_instance,
            product=product_instance
        )
        if not created:
            # If the item already existed, you might want to return a 409 Conflict
            # or just return the existing item and a specific message
            raise serializers.ValidationError({"detail": "Product already in wishlist."})
            
        return wishlist_item


class CartSerializer(serializers.ModelSerializer):
    # This is the change: Automatically set user from the authenticated request
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())
    
    product = ProductInfoSerializer(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=ProductInfo.objects.all(), 
        source='product', 
        write_only=True
    )

    class Meta:
        model = Cart
        fields = ['id', 'user', 'product', 'product_id', 'quantity', 'sub_total', 'total_price', 'created_at', 'updated_at']

    def validate_quantity(self, value):
        # IMPORTANT: When using HiddenField, `self.initial_data` might not contain 'user' directly.
        # Instead, access the product instance already resolved by product_id
        # For validation involving `product`, ensure `product` is in `initial_data` or `data`
        # Or, if `product_id` is reliable:
        product_id = self.initial_data.get('product_id')
        if product_id:
            try:
                product = ProductInfo.objects.get(id=product_id)
                if value <= 0:
                    raise serializers.ValidationError("Quantity must be greater than 0.")
                if value > product.quantity:
                    raise serializers.ValidationError(f"Requested quantity ({value}) exceeds available stock ({product.quantity}).")
            except ProductInfo.DoesNotExist:
                raise serializers.ValidationError("Invalid product ID.")
        return value

    def validate(self, data):
        # 'product' in data will be the ProductInfo instance because of source='product'
        product = data['product']
        quantity = data['quantity']
        data['sub_total'] = product.product_price * quantity
        data['total_price'] = data['sub_total']  # Adjust if taxes or discounts apply
        return data

    def create(self, validated_data):
        # Use get_or_create to handle adding or updating cart items
        user_instance = validated_data['user']
        product_instance = validated_data['product']
        quantity = validated_data['quantity']
        
        cart_item, created = Cart.objects.get_or_create(
            user=user_instance,
            product=product_instance,
            defaults={'quantity': quantity} # Default values if a new item is created
        )

        if not created:
            # If item already exists, update its quantity
            cart_item.quantity += quantity
            cart_item.save()
        
        # Recalculate totals after creation/update
        cart_item.sub_total = cart_item.product.product_price * cart_item.quantity
        cart_item.total_price = cart_item.sub_total
        cart_item.save() # Save again after updating totals

        return cart_item


# CheckoutItem Serializer
class CheckoutItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CheckoutItem
        fields = ['id', 'product_name', 'product_price', 'quantity', 'total_price', 'product_image']

class CheckoutSerializer(serializers.ModelSerializer):
    # Change this to automatically get the user from the token
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())
    
    items = CheckoutItemSerializer(many=True, read_only=True)
    cart_ids = serializers.ListField(child=serializers.IntegerField(), write_only=True, required=False)

    class Meta:
        model = Checkout
        fields = [
            'id', 'user', 'cart_ids', 'first_name', 'last_name', 'email', 'mobile_number',
            'address', 'total_amount','payment_method', 'payment_status', 'status', 'payment_id',
            'created_at', 'items'
        ]

    def validate_cart_ids(self, value):
        # Now, 'user' is available in self.context['request'].user for validation
        request_user = self.context['request'].user
        if not request_user.is_authenticated:
            raise serializers.ValidationError("User must be authenticated to process cart items.")
        
        # Filter cart items belonging to the current user
        if not Cart.objects.filter(id__in=value, user=request_user).count() == len(value):
            raise serializers.ValidationError("Invalid or unauthorized cart items.")
        return value

    def create(self, validated_data):
        cart_ids = validated_data.pop('cart_ids', [])
        user_instance = validated_data['user'] # User is here from HiddenField
        
        checkout = Checkout.objects.create(**validated_data)
        
        if cart_ids:
            cart_items = Cart.objects.filter(id__in=cart_ids, user=user_instance)
            checkout.cart.set(cart_items) # Add carts to the ManyToMany field

            for cart_item in cart_items:
                CheckoutItem.objects.create(
                    checkout=checkout,
                    product_name=cart_item.product.product_name,
                    product_price=cart_item.product.product_price,
                    quantity=cart_item.quantity,
                    total_price=cart_item.total_price,
                    # Ensure you handle product_image correctly (e.g., if it's a URL or path)
                    product_image=cart_item.product.product_image if cart_item.product.product_image else None
                )
            cart_items.delete()  # Clear cart items after successful checkout
        return checkout