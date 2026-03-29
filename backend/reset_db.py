from app import app, db

with app.app_context():
    try:
        db.drop_all()
        print("Dropped all existing tables.")
    except Exception as e:
        print(f"Error dropping tables: {e}")
        
    try:
        db.create_all()
        print("Created new tables.")
    except Exception as e:
        print(f"Error creating tables: {e}")

print("Database reset complete.")
