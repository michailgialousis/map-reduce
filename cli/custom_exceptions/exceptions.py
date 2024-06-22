class BadCredentialsException(Exception):
    """Exception raised for invalid credentials"""

    def __str__(self):
        return "BadCredentialsException: Invalid credentials"


class CredentialExistsException(Exception):
    """Exception raised for credentials already existing"""

    def __str__(self):
        return "CredentialExistsException: Invalid credentials"


class BadIDException(Exception):
    """Exception raised for bad id given """

    def __str__(self):
        return "BadIDException: Invalid id provided."
