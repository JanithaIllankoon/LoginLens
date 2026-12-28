"""Flask extensions, created here and attached to the app in create_app()."""

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager
from flask_wtf import CSRFProtect

csrf = CSRFProtect()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to continue."
# counts are kept in memory, so they start again when the app restarts
limiter = Limiter(key_func=get_remote_address, storage_uri="memory://")
