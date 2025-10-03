from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from .models import MenuItem, Category, Order, OrderItem
from .forms import CheckoutForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from decimal import Decimal

def menu_list(request):
    categories = Category.objects.all()
    cat = request.GET.get('cat')
    if cat:
        items = MenuItem.objects.filter(category__id=cat, available=True)
    else:
        items = MenuItem.objects.filter(available=True)
    return render(request, 'restaurant/menu_list.html', {'items': items, 'categories': categories})

def menu_detail(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    return render(request, 'restaurant/menu_detail.html', {'item': item})

def _get_cart(request):
    return request.session.get('cart', {})

def _save_cart(request, cart):
    request.session['cart'] = cart
    request.session.modified = True

def add_to_cart(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    cart = _get_cart(request)
    cart[str(pk)] = cart.get(str(pk), 0) + 1
    _save_cart(request, cart)
    messages.success(request, f"Added {item.title} to cart.")
    return redirect('menu')

def remove_from_cart(request, pk):
    cart = _get_cart(request)
    if str(pk) in cart:
        cart.pop(str(pk))
        _save_cart(request, cart)
        messages.info(request, "Removed item from cart.")
    return redirect('cart')

def update_cart(request):
    if request.method == 'POST':
        cart = _get_cart(request)
        for key, value in request.POST.items():
            if key.startswith('qty_'):
                item_id = key.split('_',1)[1]
                try:
                    q = int(value)
                except:
                    q = 1
                if q <= 0:
                    cart.pop(item_id, None)
                else:
                    cart[item_id] = q
        _save_cart(request, cart)
    return redirect('cart')

def cart_view(request):
    cart = _get_cart(request)
    items = []
    subtotal = Decimal('0.00')
    for item_id, qty in cart.items():
        try:
            menu_item = MenuItem.objects.get(pk=int(item_id))
        except MenuItem.DoesNotExist:
            continue
        total_price = menu_item.price * qty
        subtotal += total_price
        items.append({'menu_item': menu_item, 'quantity': qty, 'total_price': total_price})
    return render(request, 'restaurant/cart.html', {'items': items, 'subtotal': subtotal})

@login_required
def checkout(request):
    cart = _get_cart(request)
    if not cart:
        messages.error(request, "Your cart is empty.")
        return redirect('menu')

    items = []
    subtotal = Decimal('0.00')
    for item_id, qty in cart.items():
        menu_item = get_object_or_404(MenuItem, pk=int(item_id))
        total_price = menu_item.price * qty
        subtotal += total_price
        items.append({'menu_item': menu_item, 'quantity': qty, 'total_price': total_price})

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.total = subtotal
            order.save()
            # create order items
            for entry in items:
                OrderItem.objects.create(
                    order=order,
                    menu_item=entry['menu_item'],
                    quantity=entry['quantity'],
                    price=entry['menu_item'].price
                )
            # simulate payment success
            order.status = 'paid'
            order.save()
            # clear cart
            request.session['cart'] = {}
            messages.success(request, "Order placed successfully!")
            return redirect('order_success', order_id=order.id)
    else:
        form = CheckoutForm(initial={'name': request.user.get_full_name() or request.user.username})
    return render(request, 'restaurant/checkout.html', {'form': form, 'items': items, 'subtotal': subtotal})

@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    return render(request, 'restaurant/order_success.html', {'order': order})

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'restaurant/order_history.html', {'orders': orders})
