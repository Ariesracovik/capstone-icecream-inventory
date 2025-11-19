#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import sys



def initialize_app_env(): 
    from decouple import config 
    import os 

    current_env = config('ENV_NAME')
    print(current_env)
    if current_env == 'production':
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings.production')
    elif current_env == 'staging':
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings.staging')
    elif current_env == 'development':
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings.development')
    # else:
    #     os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings.development')


def main():
    """Run administrative tasks."""
    initialize_app_env()
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()