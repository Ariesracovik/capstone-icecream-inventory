#!/bin/sh
set -e

echo "Running database migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput    

echo "Populating database with initial data..."
python manage.py loaddata bigger_data.json


echo "Creating superuser if not exists..."
python manage.py createsuperuser --noinput || true


echo "Starting application..."
exec "$@"
