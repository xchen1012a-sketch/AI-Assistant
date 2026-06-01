from slowapi import Limiter
from slowapi.util import get_remote_address

# Do not pass config_filename to avoid Windows GBK/UTF-8 decode errors.
# Rate limit values are managed via app settings, not slowapi env config.
limiter = Limiter(key_func=get_remote_address, default_limits=[])
