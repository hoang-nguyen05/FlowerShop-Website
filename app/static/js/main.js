// Main JavaScript file for Flower Shop Website

$(document).ready(function() {
    // Update cart count
    updateCartCount();
    
    // Add to cart functionality
    $('.add-to-cart-btn').on('click', function(e) {
        e.preventDefault();
        const productId = $(this).data('product-id');
        const quantity = parseInt($('#quantity-' + productId).val()) || 1;
        
        $.post('/cart/add/' + productId, { quantity: quantity }, function(response) {
            updateCartCount();
            alert('Sản phẩm đã được thêm vào giỏ hàng!');
        }).fail(function() {
            alert('Có lỗi xảy ra khi thêm sản phẩm vào giỏ hàng!');
        });
    });
    
    // Update quantity in cart
    $('.update-cart-btn').on('click', function(e) {
        e.preventDefault();
        const productId = $(this).data('product-id');
        const quantity = parseInt($('#quantity-' + productId).val());
        
        if (quantity <= 0) {
            if (confirm('Bạn có chắc muốn xóa sản phẩm này khỏi giỏ hàng?')) {
                window.location.href = '/cart/remove/' + productId;
            }
            return;
        }
        
        $.post('/cart/update/' + productId, { quantity: quantity }, function(response) {
            if (response.success) {
                updateCartCount();
                location.reload();
            } else {
                alert(response.message);
            }
        }).fail(function() {
            alert('Có lỗi xảy ra khi cập nhật giỏ hàng!');
        });
    });
});

function updateCartCount() {
    // Since we're using session storage for cart, we'll calculate from there
    const cart = JSON.parse(sessionStorage.getItem('cart') || '[]');
    const count = cart.reduce((total, item) => total + item.quantity, 0);
    $('#cart-count').text(count);
}