class ConversationServiceError(Exception):
    pass


class ConversationNotFound(ConversationServiceError):
    pass


class ConversationConflict(ConversationServiceError):
    pass
