web: python manage.py migrate && python initialize_db.py && python manage.py collectstatic --no-input && gunicorn config.wsgi:application
