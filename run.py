from app import create_app
from app.models import db, User, Category, Product
import os

app = create_app()

# Removed @app.before_first_request decorator as it's deprecated in newer Flask versions
# Tables will be created in the main execution block below

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # Create default admin user if not exists
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(
                username='admin',
                email='admin@example.com',
                first_name='System',
                last_name='Administrator',
                is_admin=True
            )
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            db.session.commit()
            print("Created default admin user: admin / admin123")
    
    app.run(debug=True, host='0.0.0.0', port=80)  # thay port=5000 thành port=80