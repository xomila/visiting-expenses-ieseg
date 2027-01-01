#!/usr/bin/env bash
# What Render runs before every deploy. Stops at the first error.
set -o errexit

pip install -r requirements.txt            # the building blocks
python manage.py collectstatic --no-input  # gather css, js and fonts for WhiteNoise
python manage.py migrate                   # create or update the tables in Supabase

# Plan B only: if your laptop cannot reach Supabase, Render can create the superadmin.
# Add DJANGO_SUPERUSER_USERNAME and DJANGO_SUPERUSER_PASSWORD on Render's Environment page.
if [ -n "$DJANGO_SUPERUSER_USERNAME" ]; then
  python manage.py createsuperuser --noinput --email "" || true
fi

# Demo only: with DEMO_PASSWORD set, every deploy resets the three fictional demo accounts
# (fao.demo, isolberg, dokafor) and their claims. Never set it on a real service.
if [ -n "$DEMO_PASSWORD" ]; then
  python manage.py seed_demo --password "$DEMO_PASSWORD"
fi
