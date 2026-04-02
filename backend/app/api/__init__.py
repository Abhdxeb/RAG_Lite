import sys
current_path = __file__.replace('\\', '/')
backend_path = current_path.replace('/app/api/__init__.py', '')
sys.path.append(backend_path)

from app.api.endpoints import router

__all__ = [
    'router'
]