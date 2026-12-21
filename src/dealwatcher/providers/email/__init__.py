from dealwatcher.providers.email.base import EmailDispatchPayload, EmailDispatchResult, EmailProvider
from dealwatcher.providers.email.postmark import PostmarkEmailProvider
from dealwatcher.providers.email.smtp import SmtpFallbackEmailProvider

__all__ = [
    "EmailDispatchPayload",
    "EmailDispatchResult",
    "EmailProvider",
    "PostmarkEmailProvider",
    "SmtpFallbackEmailProvider",
]
