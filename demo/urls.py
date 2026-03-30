from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static
urlpatterns = [
    path('',views.home,name='home'),
    path('customer_login', views.customer_login, name='customer_login'),
    path('customer_register',views.customer_register, name='customer_register'),
    path('customer_profile/',views.customer_profile, name='customer_profile'),
    path('customer_logout/',views.customer_logout,name='customer_logout'),

    path('admin_login/',views.admin_login,name='admin_login'),
    path('admindashboard/',views.admindashboard,name='admindashboard'),
    
    path('admin_logout/',views.admin_logout,name='admin_logout'),
    path('addcategory',views.addcategory, name='addcategory'),
    path('viewcategory',views.viewcategory,name='viewcategory'),
    path('updatecategory/<int:category_id>/', views.updatecategory, name='updatecategory'),
    path('delete_category/<int:category_id>/', views.deletecategory, name='delete_category'),
    path('customer_list/', views.customer_list, name='customer_list'),
    path('addproduct',views.addproduct,name='addproduct'),
    path('viewproducts',views.viewproducts, name='viewproducts'),
    path('edit_product/<int:product_id>/', views.updateproduct, name='updateproduct'),
    path('delete_product/<int:pk>/', views.delete_product, name='delete_product'),
    path('checkout_admin_view/', views.checkout_admin_view, name='checkout_admin_view'),
    path('checkout_detail_view/<int:checkout_id>/', views.checkout_detail_view, name='custom_checkout_detail'),
    path('view-label/<int:checkout_id>/', views.view_label, name='view_label'),

    
    path('get-product/<int:product_id>/', views.get_product, name='get_product'),
    path('product-detail/<int:product_id>/', views.product_detail, name='product_detail'),
    path('catagory/products', views.all_products_by_filter, name='all_products_by_filter'),
    path('submit-review/<int:product_id>/', views.submit_review, name="submit_review"),

    path("wishlist/add/<int:product_id>/", views.add_to_wishlist, name="add_to_wishlist"),
    path('wishlist/', views.view_wishlist, name='view_wishlist'),
    path('wishlist/remove/<int:product_id>/', views.remove_from_wishlist, name='remove_from_wishlist'),

    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/',views.cart_view,name='cart_view'),
    path('cart/remove/<int:product_id>/', views.delete_cart_item, name='delete_cart_item'),
    path('update-cart-quantity/', views.update_cart_quantity, name='update_cart_quantity'),

    path('checkout/', views.checkout, name='checkout'),
    path('order_complete/', views.order_complete, name='order_complete'),
    path('order_history/', views.order_history, name='order_history'),
    path('order_details/<int:order_id>/', views.order_details, name='order_details'),

    path('api/api_login/', views.login_api, name='api_login'),
    path('api/wishlist_api/', views.wishlist_api, name='wishlist_api'),
    path('api/cart_api/', views.cart_api, name='cart_api'),
    path('api/checkout_api/', views.checkout_api, name='checkout_api'),

    # =========================Send data through APIs =====================================
    path('api/all_products_api/', views.all_products_api, name='all_products_api'),
]



if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)