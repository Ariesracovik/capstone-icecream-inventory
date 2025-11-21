
## This readme is for you to get started with docker

In order for us to develop locally and also spin up docker, I had to use multiple settings setup in django.

Before we had settings.py which consists of a singular settings for our django application.

I re-named settings.py -> base.py and created two files, production.py and development.py.

Currently the differences between these two files is the development.py use our local sqlite3 database, while production.py use mysql database settings.

The Dockerfile, docker-compose.yaml and entrypoint.sh are the new addtions for us to spin up docker.

The Dockerfile consists of configurations specifically for the django app.
The docker-compose has yamls for two services, mysql and web (django app).

Before you spin up docker, ensure the "ENV_NAME" in the .env file is "production", also if you use the local python manage.py runserver, change this variable to "development". This would switch to the development settings.


We would need to be at the root of the project and run
- docker compose up --build -d

This would collect and build the django and mysql images and containers

When you first start up the containers, everything to begin using the django app is automated in the entrypoint.sh file.

for example, migrating, loading the bigger_data.json, superuser, etc.

your default superuser would be admin, with the password admin123

To stop the containers: 
- docker compose down


Thanks!, PM me if you having any difficulties - Patrick