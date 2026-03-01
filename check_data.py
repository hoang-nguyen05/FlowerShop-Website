from app import create_app
from app.models import db, Category, Product

app = create_app()
with app.app_context():
    cats = Category.query.all()
    prods = Product.query.all()
    
    print('Categories:')
    for c in cats:
        print(f'- {c.name}')
    
    print('\nProducts:')
    for p in prods:
        print(f'- {p.name} (Category: {p.category_obj.name})')