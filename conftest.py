import sys
from unittest.mock import MagicMock

for mod in [
    "curl_cffi",
    "curl_cffi.requests",
    "kafka",
    "kafka.errors",
    "kafka.admin",
    "aws_msk_iam_sasl_signer",
    "psycopg2",
]:
    sys.modules[mod] = MagicMock()