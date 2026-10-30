from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import get_settings

# ponytail: in-memory counters are per process; point storage_uri at Redis if the API runs
# several uvicorn workers behind one address.
limiter = Limiter(key_func=get_remote_address, enabled=get_settings().rate_limit_enabled)
