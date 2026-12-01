import os
import sys
from unittest.mock import MagicMock

sys.modules['psycopg2'] = MagicMock()
sys.modules['psycopg2.extras'] = MagicMock()
sys.modules['psycopg2.pool'] = MagicMock()
sys.modules['snowflake.connector'] = MagicMock()
sys.modules['redis'] = MagicMock()
sys.modules['redis.asyncio'] = MagicMock()
os.environ.setdefault("REDIS_HOST", "localhost")
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("ANTHROPIC_API_KEY", "test")