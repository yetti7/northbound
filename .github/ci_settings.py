"""CI fixtures only. .github is excluded from the runtime image."""
import os
from django.conf import global_settings
from reading_challenge.settings import *

PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher', *global_settings.PASSWORD_HASHERS]
if os.environ.get('CI_SQLITE_FILE'):
    DATABASES['default']['TEST'] = {'NAME': os.environ['CI_SQLITE_FILE']}
