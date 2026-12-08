# teachlink
TeachLink is an educational technology platform that connects students with qualified lecturers for online and physical lessons


## Setup (Windows)

You need Python 3.12 or newer and Git

1. Clone this repo(outside OneDrive) and open the folder in VS Code.
2. Create a virtual environment: 'python -m venv venv'
3. Switch it on: 'venv\Scripts\activate'
4. Install the packages: 'pip install -r requirements.txt'
5. Create the local database: 'python manage.py migrate'
6. Create your own admin login: 'python manage.py createsuperuser' (the database is not shared, so everyone makes their own)
7. Start the server: 'python manage.py runserver'
8. Open http://127.0.0.1:8000/admin/ and log in.

Run Django commands as 'python manage.py ...'. On some laptops 'django-admin' is blocked by Windows security.