"""Reader configuration: how often a download is retried and where log messages go.

Every reader accepts ``cls_logger`` and many accept ``cls_retry_policy``; this module publishes the
types of both arguments.
"""

from opendata_b3._internal.utils.retry import LogEmitter, RetryPolicy


__all__ = ["LogEmitter", "RetryPolicy"]
