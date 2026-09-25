import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

os.environ['HF_HOME'] = r'D:\hf_cache'
os.environ['TEMP'] = r'D:\temp'
os.environ['TMP'] = r'D:\temp'
os.environ['HF_DEACTIVATE_ASYNC_LOAD'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

PLANA_DIR = ROOT_DIR / "PlanAProject"
if PLANA_DIR.exists() and str(PLANA_DIR) not in sys.path:
    sys.path.insert(0, str(PLANA_DIR))

try:
    from dotenv import load_dotenv
    env_path = BASE_DIR / ".env"
    if env_path.exists():
        load_dotenv(env_path, override=True)
except ImportError:
    pass

SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-denso-hackathon-new-idea-zero-error-2026')
DEBUG = True
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'core',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# 100% Dedicated Storage inside NewIdea (No overlapping with other folders)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'vi-vn'
TIME_ZONE = 'Asia/Ho_Chi_Minh'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
QDRANT_STORAGE = BASE_DIR / 'qdrant_storage'
NEO4J_STORAGE = BASE_DIR / 'neo4j_storage'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Google Gemini API Settings for ParaSearch Multi-Query
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')

# Hugging Face & AI Model Settings
HF_TOKEN = os.getenv('HF_TOKEN', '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')
NGROK_AUTH_TOKEN = os.getenv('NGROK_AUTH_TOKEN', '3Jm0SfSv5kLVbuUekLc3mGsZgRF_2gMT27A2HRXEbWq2Kc3am')
QWEN_VL_MODEL = os.getenv('QWEN_VL_MODEL', 'Qwen/Qwen2.5-VL-72B-Instruct')
VLLM_BASE_URL = os.getenv('VLLM_BASE_URL', '')
VLLM_API_KEY = os.getenv('VLLM_API_KEY', 'EMPTY')
VLLM_MODEL = os.getenv('VLLM_MODEL', 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ')

# Neo4j Settings (Dedicated Container for NewIdea)
NEO4J_URI = os.getenv('NEO4J_URI', 'bolt://localhost:7688')
NEO4J_USER = os.getenv('NEO4J_USER', 'neo4j')
NEO4J_PASSWORD = os.getenv('NEO4J_PASSWORD', 'denso2026')

# Qdrant Vector Engine (Dedicated Container for NewIdea)
QDRANT_HOST = os.getenv('QDRANT_HOST', 'localhost')
QDRANT_PORT = int(os.getenv('QDRANT_PORT', '6335'))

