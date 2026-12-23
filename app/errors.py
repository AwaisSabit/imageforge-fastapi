"""One error type so every endpoint returns the same error shape."""


class ImageForgeError(Exception):
    def __init__(self, status_code, code, message):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def bad_request(message, code="invalid_input"):
    return ImageForgeError(400, code, message)
