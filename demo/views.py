
from venv import logger
from django.shortcuts import render,get_object_or_404,redirect
from django.contrib.auth import authenticate, login,logout
from django.http import  JsonResponse
from django.forms import ValidationError
from datetime import date
from demo.serializers import CartSerializer, CategorySerializer, CheckoutSerializer, ProductInfoSerializer, WishlistSerializer
from .models import  Cart, Category, Checkout, CheckoutItem, NewUser, ProductInfo, ProductReview, Wishlist
from django.contrib import messages
from django.db.models import Sum, Avg
from decimal import Decimal
from django.contrib.auth.decorators import login_required
import re
from datetime import datetime




def customer_register(request):
    current_date = date.today()
    if request.method == 'POST':
        try:
            form_data = request.POST
            required_fields = ['first_name', 'last_name', 'email', 'phone', 'password']
            missing_fields = [field for field in required_fields if field not in form_data or not form_data[field].strip()]
            # Check for missing required fields
            if missing_fields:
                raise ValidationError(f"Missing fields: {', '.join(missing_fields)}")

            phone = form_data['phone']

            if NewUser.objects.filter(phone=phone).exists():
                raise ValidationError('An account with the Phone Number ' +phone+  ' already exists.')

            email = form_data['email']
            username = form_data['email'] 

            if NewUser.objects.filter(email=email).exists():
                raise ValidationError("An account with the email " +email+ " already exists.")

            if NewUser.objects.filter(username=username).exists():
                raise ValidationError("An account with the username " +username+ " already exists.")
            user_profile = NewUser(
                first_name=form_data['first_name'],
                last_name=form_data['last_name'],
                username=username,
                email=email,
                phone=phone,
                user_type='customer',
                date_registered=current_date,
            )
            user_profile.set_password(form_data['password'])
            user_profile.save()

            messages.success(request, "Registration successful! Please log in.")
            return redirect('customer_register')

        except ValidationError as e:
            messages.error(request, str(e))
        except Exception as e:
            logger.error(f"Error in user_register: {str(e)}")
            messages.error(request, "An unexpected error occurred. Please try again later.")

        return redirect('customer_register')  # Redirect back to the registration page on error
    else:
        return render(request, 'register.html')



def customer_login(request):
    try:
        if request.user.is_authenticated:
            if request.user.is_superuser == 1:
                return redirect('admindashboard')
            elif request.user.user_type == 'customer':
                return redirect('/')

        if request.method == 'POST':
            username = request.POST.get('username')
            password = request.POST.get('password')

            user = authenticate(request, username=username, password=password)

            if user:
                if user.user_type == 'customer':
                    login(request, user)
                    return redirect('/')
                elif user.user_type == 'admin':
                    login(request, user)
                    return redirect('admindashboard')
            else:
                # Invalid credentials
                messages.error(request, "Invalid username or password!")
                return redirect('customer_login')  # Redirect back to login page with a message
        return render(request, 'login.html')
    except Exception as e:
        messages.error(request, "An unexpected error occurred. Please try again.")
        return render(request, 'login.html') 
    

@login_required
def customer_profile(request):
    user = request.user
    if user.user_type != 'customer':
        messages.error(request, 'Access restricted to customers only.')
        return redirect('login')  # Or a different page

    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')

        # Check for unique email
        if NewUser.objects.filter(email=email).exclude(id=user.id).exists():
            messages.error(request, 'This email is already in use.')
            return render(request, 'my-account.html', {'user': user})

        # Update user profile
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.phone = phone
        user.save()

        messages.success(request, 'Profile updated successfully!')
        return redirect('customer_profile')

    return render(request, 'my-account.html', {'user': user})
        

def customer_logout(request):
    logout(request)
    return redirect('customer_login')



# ==============================================================admin==============================================================

def admin_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            if user.is_superuser == 1:
                login(request, user)
                return redirect('admindashboard') 
            else:
                messages.error(request, "You are not authorized to access the admin dashboard.")
        else:
            messages.error(request, "Invalid username or password.")
    return render(request, 'admin/admin_login.html')

def admin_logout(request):
    logout(request)
    return redirect('admin_login') 

def customer_list(request):
    customers = NewUser.objects.filter(is_staff=False, is_superuser=False).order_by('-date_joined')
    return render(request, 'admin/customer_list.html', {'customers': customers})


@login_required
def admindashboard(request):
    # --- Your existing metrics calculations ---
    total_sales = CheckoutItem.objects.aggregate(total_sales=Sum('quantity'))['total_sales'] or 0
    total_revenue = Checkout.objects.aggregate(total_revenue=Sum('total_amount'))['total_revenue'] or 0
    total_orders = Checkout.objects.count()
    total_customers = NewUser.objects.filter(checkout__isnull=False).distinct().count()
    average_order_value = Checkout.objects.aggregate(aov=Avg('total_amount'))['aov'] or 0
    pending_orders = Checkout.objects.filter(status='Pending').count()
    delivered_orders = Checkout.objects.filter(status='Delivered').count()
    # --- End of existing metrics calculations ---


    # --- Fetch Low Stock Products and Serialize for JavaScript ---
    low_stock_products_json = ProductInfo.objects.filter(quantity__lt=5).order_by('quantity')

    context = {
        'total_sales': total_sales,
        'total_revenue': total_revenue,
        'total_orders': total_orders,
        'total_customers': total_customers,
        'average_order_value': round(float(average_order_value), 2) if average_order_value else 0,
        'pending_orders': pending_orders,
        'delivered_orders': delivered_orders,
        'low_stock_products': low_stock_products_json,
    }

    return render(request, 'admin/admin_dashboard.html', context)



def addcategory(request):
    categories = Category.objects.all()
    if request.method == 'POST':
        category_name = request.POST.get('category_name')
        category_description = request.POST.get('category_description')
        category_image = request.FILES.get('category_image')

        Category.objects.create(
            category_name=category_name,
            category_description=category_description,
            category_image=category_image
        )
        messages.success(request, 'Category added successfully')  
        return redirect('addcategory')
    return render(request, 'admin/add_category.html', {'categories': categories})

def viewcategory(request):
    categories = Category.objects.all().order_by('-id')
    return render(request, 'admin/view_category.html', {'categories': categories})

def updatecategory(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        category.category_name = request.POST.get('category_name', category.category_name)
        category.category_description = request.POST.get('category_description', category.category_description)

        if 'category_image' in request.FILES:
            category.category_image = request.FILES['category_image']

        category.save()
        return redirect('viewcategory')
    return render(request, 'admin/edit_catagory.html', {'category': category,})

def deletecategory(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    category.delete()
    return redirect('viewcategory')

def addproduct(request):
    categories = Category.objects.all()

    if request.method == "POST":
        product_name = request.POST.get("product_name")
        category_id = request.POST.get("category")
        product_mrp = request.POST.get("product_mrp")
        product_price = request.POST.get("product_price")
        product_weight = request.POST.get("product_weight")
        product_brand = request.POST.get("product_brand")
        material = request.POST.get("material")
        gemstone_type = request.POST.get("gemstone_type")
        size = request.POST.get("size")
        product_description = request.POST.get("product_description")
        product_image = request.FILES.get("product_image")
        quantity = int(request.POST.get('quantity', 0))

        category = get_object_or_404(Category, id=category_id)

        product = ProductInfo.objects.create(
            category=category,
            product_name=product_name,
            product_mrp=product_mrp,
            product_price=product_price,
            product_weight=product_weight,
            product_brand=product_brand,
            material=material,
            gemstone_type=gemstone_type,
            size=size,
            product_description=product_description,
            product_image=product_image,
            quantity=quantity,
        )
        product.update_stock_status()  # Update stock status based on quantity

        return redirect("addproduct")

    return render(request, "admin/add_product.html", {"categories": categories})

def viewproducts(request):
    products = ProductInfo.objects.all().order_by('-created_at')
    categories = Category.objects.all()
    selected_category = request.GET.get('category')
    
    if selected_category:
        products = products.filter(category_id=selected_category)

    return render(request, 'admin/view_products.html', {
        'products': products,
        'categories': categories,
        'selected_category': selected_category,
    })

def updateproduct(request, product_id):
    product_instance = get_object_or_404(ProductInfo, id=product_id)
    categories = Category.objects.all()
    
    if request.method == 'POST':
        category_id = request.POST.get('category')
        product_name = request.POST.get('product_name')
        product_description = request.POST.get('product_description')
        product_price = request.POST.get('product_price')
        product_mrp = request.POST.get('product_mrp')
        product_image = request.FILES.get('product_image')
        product_weight = request.POST.get('product_weight')
        product_brand = request.POST.get('product_brand')
        material = request.POST.get('material')
        gemstone_type = request.POST.get('gemstone_type')
        size = request.POST.get('size')
        quantity = int(request.POST.get('quantity', product_instance.quantity))
        
        product_instance.category_id = category_id
        product_instance.product_name = product_name
        product_instance.product_description = product_description
        product_instance.product_price = product_price
        product_instance.product_mrp = product_mrp
        product_instance.product_weight = product_weight
        product_instance.product_brand = product_brand
        product_instance.material = material
        product_instance.gemstone_type = gemstone_type
        product_instance.size = size
        product_instance.quantity = quantity
        
        if product_image:
            product_instance.product_image = product_image
        
        product_instance.save()
        product_instance.update_stock_status()  # Update stock status based on quantity
        return redirect('viewproducts')
    
    return render(request, 'admin/edit_product.html', {
        'product': product_instance,
        'categories': categories
    })

def delete_product(request, pk):
    product = get_object_or_404(ProductInfo, pk=pk)
    product.delete()
    messages.success(request, 'Product deleted successfully!')
    return redirect('viewproducts')


def checkout_admin_view(request):
    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        new_status = request.POST.get('status')
        checkout = get_object_or_404(Checkout, id=order_id)
        checkout.status = new_status
        checkout.save()
        return JsonResponse({'success': True, 'message': 'Status updated successfully'})
    checkouts = Checkout.objects.all().order_by('-created_at')

    context = {
        'checkouts': checkouts,
    }
    return render(request, 'admin/checkout_admin.html', {'checkouts': checkouts})


def checkout_detail_view(request, checkout_id):
    checkout = get_object_or_404(Checkout, id=checkout_id)
    cart_items = checkout.items.all()
    context = {
        'checkout': checkout,
        'cart_items': cart_items,
    }
    return render(request, 'admin/checkout_detail.html', context)


def view_label(request, checkout_id):
    checkout = get_object_or_404(Checkout, id=checkout_id)
    return render(request, 'admin/print_bill.html', {'checkout': checkout})






# ========================admin end================================================================

# =========================customer start================================================================



def home(request):
    categories = Category.objects.all()
    category_data = [
        {'category': category} for category in categories
    ]
    selected_category_id = request.GET.get('category')
    if not selected_category_id and categories.exists():
        selected_category_id = categories.first().id

    # Fetch products based on selected category
    products = ProductInfo.objects.all()

    # Context for template
    context = {
        'category_data': category_data,
        'products': products,
        'selected_category_id': selected_category_id,
        'all_category': categories,  # For category navigation
    }
    return render(request, 'home.html', context)




def get_product(request, product_id):
    product = get_object_or_404(ProductInfo, id=product_id)
    product_data = {
        "id": product.id,
        "name": product.product_name,
        "price": float(product.product_price),  # Convert to float for JSON
        "mrp": float(product.product_mrp),     # Include MRP for completeness
        "description": product.product_description if product.product_description else "No description available.",
        "image": product.product_image.url if product.product_image else "/static/default-image.jpg",
        "weight": product.product_weight,
        "brand": product.product_brand,
        "material": product.material,
        "gemstone_type": product.gemstone_type if product.gemstone_type else "N/A",
        "size": product.size if product.size else "N/A",
        "stock": product.stock,
        "quantity": product.quantity,
    }
    return JsonResponse(product_data)


def all_products_by_filter(request):
    categories = Category.objects.all()
    category_data = [{'category': category} for category in categories]

    selected_category_id = request.GET.get('category')
    products = ProductInfo.objects.all()
    if selected_category_id:
        try:
            selected_category_id = int(selected_category_id)
            products = products.filter(category_id=selected_category_id)
        except (ValueError, TypeError):
            products = ProductInfo.objects.none()

    context = {
        'category_data': category_data,
        'products': products,
        'selected_category_id': selected_category_id,
        'all_category': categories,
    }
    return render(request, 'products_on_filter.html', context)




def product_detail(request, product_id):
    product = get_object_or_404(ProductInfo, id=product_id)
    categories = Category.objects.all()
    category_data = [{'category': category} for category in categories]
    reviews = ProductReview.objects.filter(product=product).order_by('-created_at')
    average_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0

    context = {
        'product': product,
        'category_data': category_data,
        'reviews': reviews,
        'average_rating': round(average_rating, 1),
    }
    return render(request, "product-detail.html", context)




def category_list_user(request):
    categories = Category.objects.all()
    category_data = []
    for category in categories:
        products = ProductInfo.objects.filter(category=category)  # Fetch related products
        category_data.append({
            'category': category,
            'products': products,
        })  
    context = {'categories': categories,'category_data':category_data
}
    return render(request, 'category_list.html', context)


def products_list_by_category(request, category_id):
    categories = Category.objects.all()
    category_data = []
    for category in categories:
        products = ProductInfo.objects.filter(category=category)  # Fetch related products
        category_data.append({
            'category': category,
            'products': products,
        })  
    selected_category = get_object_or_404(Category, id=category_id)
    products = ProductInfo.objects.filter(category=selected_category)
    context = {
        'categories': categories,
        'products': products,
        'selected_category': selected_category,
        'category_data':category_data


    }
    return render(request, 'category_by_filter.html', context)



def product_detail(request, product_id):
    product = get_object_or_404(ProductInfo, id=product_id)
    categories = Category.objects.all()
    reviews = ProductReview.objects.filter(product=product).order_by('-created_at')
    average_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0

    if request.method == "POST":
        quantity = int(request.POST.get("quantity", 1))  # Get quantity from form
        if quantity <= 0:
            return JsonResponse({"success": False, "error": "Invalid quantity selected."}, status=400)
        if quantity > product.quantity:
            return JsonResponse({"success": False, "error": "Not enough stock available."}, status=400)

        cart_item, created = Cart.objects.get_or_create(user=request.user, product=product)
        cart_item.quantity = quantity
        cart_item.sub_total = product.product_price * quantity
        cart_item.total_price = cart_item.sub_total  # You can add discount logic later
        cart_item.save()

        return JsonResponse({"success": True})

    category_data = []
    for category in categories:
        products = ProductInfo.objects.filter(category=category)  # Fetch related products
        category_data.append({
            'category': category,
            'products': products,
        })  
    return render(request, "product-detail.html", {
        "product": product,
        "categories": categories,  # Pass categories directly instead of category_data
        "reviews": reviews,
        "average_rating": round(average_rating, 1),
        'category_data':category_data
    })


  # Add this import

@login_required
def submit_review(request, product_id):
    if request.method == "POST":
        product = get_object_or_404(ProductInfo, id=product_id)
        title = request.POST.get("title", "").strip()
        content = request.POST.get("content", "").strip()
        rating = request.POST.get("rating", "")

        # Validate inputs
        if not title:
            return JsonResponse({'success': False, 'error': 'Review title is required.'}, status=400)
        if not content:
            return JsonResponse({'success': False, 'error': 'Review content is required.'}, status=400)
        if not rating:
            return JsonResponse({'success': False, 'error': 'Rating is required.'}, status=400)

        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                return JsonResponse({'success': False, 'error': 'Rating must be between 1 and 5.'}, status=400)
        except ValueError:
            return JsonResponse({'success': False, 'error': 'Invalid rating value.'}, status=400)

        # Create review
        review = ProductReview.objects.create(
            product=product,
            user=request.user,
            title=title,
            content=content,
            rating=rating,
        )
        return JsonResponse({
            'success': True,
            'message': 'Review submitted successfully!',
            'title': review.title,
            'content': review.content,
            'rating': review.rating,
            'user': review.user.username,
            'created_at': review.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        })

    return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=400)


def add_to_wishlist(request, product_id):
    user = request.user
    if user.is_authenticated:
        product = get_object_or_404(ProductInfo, id=product_id)

        # Check if the product is already in the wishlist
        if Wishlist.objects.filter(user=request.user, product=product).exists():
            return JsonResponse({"status": "exists"})

        # If not, add to wishlist
        Wishlist.objects.create(user=request.user, product=product)
        return JsonResponse({"status": "added"})
    else:
        return redirect('login_view')



def view_wishlist(request):
    user = request.user
    if user.is_authenticated:
        wishlist_items = Wishlist.objects.filter(user=request.user).select_related('product')
        carts = Cart.objects.filter(user=request.user)  
        total_price = sum(cart.total_price for cart in carts)

        categories = Category.objects.all()
        category_data = []
        for category in categories:
            products = ProductInfo.objects.filter(category=category)  # Fetch related products
            category_data.append({
                'category': category,
                'products': products,
            })  
        context = {
            'wishlist_items': wishlist_items, 
            'carts': carts, 
            'total_price': total_price, 
            'categories': categories,
            'category_data':category_data
            }
       
        return render(request, 'wishlist.html', context)
    else:
        return redirect('login_view')

@login_required
def remove_from_wishlist(request, product_id):
    product = get_object_or_404(ProductInfo, id=product_id)
    wishlist_item = Wishlist.objects.filter(user=request.user, product=product)
    if wishlist_item.exists():
        wishlist_item.delete()
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False, 'error': 'Item not found in wishlist'})


def add_to_cart(request, product_id):
    user = request.user
    if not user.is_authenticated:
        return JsonResponse({"error": "Authentication required"}, status=403)

    product = get_object_or_404(ProductInfo, id=product_id)

    # Check if item already exists in cart
    cart_item, created = Cart.objects.get_or_create(
        user=request.user, 
        product=product,
        defaults={
            'quantity': 1, 
            'sub_total': product.product_price,
            'total_price': product.product_price  # Initial total price
        }
    )

    if not created:  # If the item already exists, update quantity
        if cart_item.quantity + 1 > product.quantity:  # Check stock limit
            return JsonResponse({
                "status": "error",
                "error": f"Only {product.quantity} items available in stock."
            }, status=400)

        cart_item.quantity += 1
        cart_item.sub_total = round(cart_item.quantity * product.product_price)
        cart_item.total_price = cart_item.sub_total  # Update total price
        cart_item.save()

    # Fetch updated cart data
    total_cart_items = Cart.objects.filter(user=request.user).count()
    total_cart_price = sum(cart.total_price for cart in Cart.objects.filter(user=request.user))

    return JsonResponse({
        "status": "success",
        "message": f"{product.product_name} added to cart!",
        "cart_count": total_cart_items,
        "cart_total_price": total_cart_price
    })


def cart_view(request):
    user = request.user
    if not user.is_authenticated:
        return redirect('login_view')

    carts = Cart.objects.filter(user=user)
    total_price = 0  # Initialize total price

    # Update cart items without discount
    for cart in carts:
        cart.sub_total = round(cart.quantity * float(cart.product.product_price), 2)
        cart.total_price = cart.sub_total  # Ensure total price updates correctly
        total_price += cart.sub_total

    categories = Category.objects.all()
    category_data = []
    for category in categories:
        products = ProductInfo.objects.filter(category=category)  # Fetch related products
        category_data.append({
            'category': category,
            'products': products,
        })  
    context = {
        'carts': carts,
        'total_price': total_price,
        'category_data':category_data

    }
    return render(request, 'view_cart.html', context)



def update_cart_quantity(request):
    if request.method == "POST":
        cart_id = request.POST.get("cart_id")
        action = request.POST.get("action")

        cart_item = get_object_or_404(Cart, id=cart_id, user=request.user)

        # Check if the action is to increase the quantity
        if action == "increase":
            # Check if the product quantity is available
            if cart_item.quantity >= cart_item.product.quantity:
                return JsonResponse({
                    "error": "You cannot increase the quantity beyond the available stock.",
                    "status": "error",
                    "swal_message": "Quantity cannot exceed available stock!"
                }, status=400)
            cart_item.quantity += 1

        elif action == "decrease" and cart_item.quantity > 1:
            cart_item.quantity -= 1

        # Calculate prices
        product_price = float(cart_item.product.product_price)
        sub_total = round(cart_item.quantity * product_price, 2)

        # Update cart item
        cart_item.sub_total = sub_total
        cart_item.total_price = sub_total
        cart_item.save()

        # Calculate total price for all items
        total_price = sum(float(item.sub_total) for item in Cart.objects.filter(user=request.user))
        total_price = round(total_price, 2)

        return JsonResponse({
            "cart_id": cart_id,
            "quantity": cart_item.quantity,
            "sub_total": sub_total,
            "total_price": total_price,
            "status": "success"
        })

    return JsonResponse({"error": "Invalid request"}, status=400)



def delete_cart_item(request,product_id):
    product = get_object_or_404(ProductInfo, id=product_id)
    cart_item = Cart.objects.filter(user=request.user, product=product)
    if cart_item.exists():
        cart_item.delete()
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False, 'error': 'Item not found in wishlist'})










@login_required
def checkout(request):
    cart_items = Cart.objects.filter(user=request.user)
    subtotal = sum(item.sub_total for item in cart_items)  # Assumes sub_total is a property or field

    if request.method == "POST":
        first_name = request.POST.get("first-name", "")
        last_name = request.POST.get("last-name", "")
        email = request.POST.get("email", "")
        mobile_number = request.POST.get("phone", "")
        address = request.POST.get("address", "")
        payment_method = request.POST.get("payment_method", "")
        check_agree = request.POST.get("check-agree")

        # Validate required fields
        if not all([first_name, last_name, email, mobile_number, address, payment_method, check_agree]):
            messages.error(request, "Please fill in all required fields and agree to the terms.")
            return redirect('checkout')

        # Calculate total amount (no shipping charges)
        total_amount = Decimal(subtotal)

        # Process cart items
        if not cart_items:
            messages.error(request, "Your cart is empty.")
            return redirect('cart')

        # Create Checkout instance
        checkout = Checkout(
            user=request.user,
            first_name=first_name,
            last_name=last_name,
            email=email,
            mobile_number=mobile_number,
            address=address,
            total_amount=total_amount,
            payment_method=payment_method,
            payment_status="Pending",
            status="Pending",
            payment_id="",  # Will be updated for online payment
        )
        checkout.save()

        # Save cart items to checkout
        checkout.cart.set(cart_items)

        # Create CheckoutItem instances
        for item in cart_items:
            product = item.product
            product.quantity -= item.quantity
            product.update_stock_status()
            product.save()

            CheckoutItem.objects.create(
                checkout=checkout,
                product_name=product.product_name,
                product_price=product.product_price,
                quantity=item.quantity,
                total_price=item.sub_total,
                product_image=product.product_image,
            )

        if payment_method == "Cash_on_delivery":
            cart_items.delete()
            return redirect("order_complete")

    return render(
        request,
        "checkout.html",
        {
            "cart_items": cart_items,
            "final_amount": subtotal,
        },
    )



@login_required
def order_complete(request):
    return render(request, 'orders_complete.html',)



def order_history(request):
    user = request.user
    if user.is_authenticated:
        orders = Checkout.objects.filter(user=user).order_by('-created_at')
        categories = Category.objects.all()
        carts = Cart.objects.filter(user=request.user)  
        total_price = sum(cart.total_price for cart in carts)
        categories = Category.objects.all()
        category_data = []
        for category in categories:
            products = ProductInfo.objects.filter(category=category)  # Fetch related products
            category_data.append({
                'category': category,
                'products': products,
            })  

        context = {
            'orders': orders,
            'carts':carts,
        'total_price':total_price,
            'category_data': category_data
        }
        return render(request, 'order_history.html', context)
    else:
        return redirect('login_view')


@login_required
def order_details(request, order_id):
    order = get_object_or_404(Checkout, id=order_id, user=request.user)
    cart_items = order.items.all()
    carts = Cart.objects.filter(user=request.user)  
    total_price = sum(cart.total_price for cart in carts)
    categories = Category.objects.all()
    category_data = []
    for category in categories:
        products = ProductInfo.objects.filter(category=category)  # Fetch related products
        category_data.append({
            'category': category,
            'products': products,
        })  
    
    context = {
        'order': order,
        'cart_items': cart_items,
        'carts': carts,
        'total_price': total_price,
        'category_data': category_data
    }
    return render(request, 'order_details.html', context)

# ======================================API FOR Receive Data=======================================================
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from rest_framework import status
# from django.views.decorators.csrf import csrf_exempt # Generally remove this for token-based APIs
from django.contrib.auth import authenticate
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated

# Import your models
from .models import NewUser, Category, ProductInfo, Wishlist, Cart, Checkout, CheckoutItem
from .serializers import ( # Import your serializers
    UserSerializer, CategorySerializer, ProductInfoSerializer,
    WishlistSerializer, CartSerializer, CheckoutSerializer, CheckoutItemSerializer
)

def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


@api_view(['POST'])
def login_api(request):
    username_input = request.data.get('username')
    password = request.data.get('password')

    try:
        user_obj = NewUser.objects.get(email=username_input)
        user = authenticate(username=user_obj.username, password=password)
    except NewUser.DoesNotExist:
        try:
            user_obj = NewUser.objects.get(phone=username_input)
            user = authenticate(username=user_obj.username, password=password)
        except NewUser.DoesNotExist:
            user_obj = None
            user = None

    if user is not None:
        tokens = get_tokens_for_user(user)
        user_serializer = UserSerializer(user)
        return Response({
            'refresh': tokens['refresh'],
            'access': tokens['access'],
            'user': user_serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


@api_view(['GET'])
def all_products_api(request):
    try:
        categories = Category.objects.all()
        category_serializer = CategorySerializer(categories, many=True)
        
        products = ProductInfo.objects.filter(is_visible=True).order_by('product_name')
        product_serializer = ProductInfoSerializer(products, many=True)

        combined_data = {
            "categories": category_serializer.data,
            "products": product_serializer.data
        }

        return Response(combined_data, status=status.HTTP_200_OK)
    except Exception as e:
        print(f"Error in all_products_api: {e}") 
        return Response({"error": "An internal server error occurred.", "details": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET', 'POST', 'DELETE'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsAuthenticated])
def wishlist_api(request):
    user = request.user

    if request.method == 'GET':
        wishlist_items = Wishlist.objects.filter(user=user)
        # Pass context for GET requests if any nested serializers or fields rely on it
        serializer = WishlistSerializer(wishlist_items, many=True, context={'request': request}) 
        return Response(serializer.data, status=status.HTTP_200_OK)

    elif request.method == 'POST':
        product_id = request.data.get('product_id')
        if not product_id:
            return Response({"product_id": "This field is required."}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            ProductInfo.objects.get(id=product_id)
        except ProductInfo.DoesNotExist:
            return Response({"product_id": "Product not found."}, status=status.HTTP_404_NOT_FOUND)

        # Fix: Pass context={'request': request} here
        serializer = WishlistSerializer(data={"product_id": product_id}, context={'request': request}) 
        if serializer.is_valid():
            try:
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            except serializers.ValidationError as e:
                return Response(e.detail, status=status.HTTP_409_CONFLICT)
            except Exception as e:
                print(f"Error adding to wishlist: {e}")
                return Response({"error": "Failed to add to wishlist", "details": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        product_id = request.data.get('product_id')
        if not product_id:
            return Response({"product_id": "This field is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            wishlist_item = Wishlist.objects.get(user=user, product__id=product_id) 
            wishlist_item.delete()
            return Response({"message": "Product removed from wishlist"}, status=status.HTTP_204_NO_CONTENT)
        except Wishlist.DoesNotExist:
            return Response({"error": "Product not found in wishlist for this user."}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(f"Error deleting wishlist item: {e}")
            return Response({"error": "An internal server error occurred while deleting.", "details": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET', 'POST', 'DELETE'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsAuthenticated])
def cart_api(request):
    user = request.user
    
    if request.method == 'GET':
        cart_items = Cart.objects.filter(user=user)
        # Fix: Pass context={'request': request} here
        serializer = CartSerializer(cart_items, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    elif request.method == 'POST':
        # Fix: Pass context={'request': request} here
        serializer = CartSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            try:
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            except serializers.ValidationError as e:
                return Response(e.detail, status=status.HTTP_400_BAD_REQUEST)
            except Exception as e:
                print(f"Error adding/updating cart item: {e}")
                return Response({"error": "Failed to add/update cart item", "details": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        product_id = request.data.get('product_id')
        if not product_id:
            return Response({"product_id": "This field is required"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            cart_item = Cart.objects.get(user=user, product__id=product_id)
            cart_item.delete()
            return Response({"message": "Product removed from cart"}, status=status.HTTP_204_NO_CONTENT)
        except Cart.DoesNotExist:
            return Response({"error": "Product not found in cart for this user."}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(f"Error deleting cart item: {e}")
            return Response({"error": "An internal server error occurred while deleting.", "details": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET', 'POST'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsAuthenticated])
def checkout_api(request):
    user = request.user
    
    if request.method == 'GET':
        checkouts = Checkout.objects.filter(user=user).prefetch_related('items')
        # Fix: Pass context={'request': request} here
        serializer = CheckoutSerializer(checkouts, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    elif request.method == 'POST':
        # Fix: Pass context={'request': request} here
        serializer = CheckoutSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            try:
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            except serializers.ValidationError as e:
                return Response(e.detail, status=status.HTTP_400_BAD_REQUEST)
            except Exception as e:
                print(f"Error during checkout: {e}")
                return Response({"error": "Failed to process checkout", "details": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)