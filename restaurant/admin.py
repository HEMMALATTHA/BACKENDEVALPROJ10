from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Category, MenuItem, Order, OrderItem

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)

@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('title','category','price','available')

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    readonly_fields = ('menu_item','quantity','price')
    extra = 0

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id','user','name','total','status','created_at')
    list_filter = ('status','created_at')
    inlines = [OrderItemInline]
