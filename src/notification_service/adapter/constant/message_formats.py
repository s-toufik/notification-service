from pycraftcore.chat import MessageFormat
from pycraftcore.mail import MailFormat

from notification_service.domain.model.notification.body_format import BodyFormat

CHAT_FORMATS: dict[BodyFormat, MessageFormat] = {
    BodyFormat.MARKDOWN: MessageFormat.markdown,
    BodyFormat.TEXT: MessageFormat.text,
}
MAIL_FORMATS: dict[BodyFormat, MailFormat] = {
    BodyFormat.MARKDOWN: MailFormat.markdown,
    BodyFormat.TEXT: MailFormat.text,
}
