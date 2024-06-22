
class BadCredentialsException(Exception):
    """Exception raised for invalid credentials"""
    pass


class CredentialExistsException(Exception):
    """Exception raised for credentials already existing"""
    pass
