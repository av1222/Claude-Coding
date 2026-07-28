#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate
python manage.py bootstrap_coa
python manage.py bootstrap_groups
python manage.py bootstrap_superuser
