import os
import sys
import uvicorn

def main():
    # Add the workspace directory to python path
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    # Check if we should run the database seed
    # We will automatically seed the database inside app/main.py when starting,
    # but we also allow triggering it via CLI.
    if "--seed" in sys.argv:
        from app.seed import seed_database
        print("Seeding database...")
        seed_database()
        print("Database seeded successfully!")
        sys.exit(0)
        
    print("Starting Meeting Intelligence Platform...")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)

if __name__ == "__main__":
    main()
