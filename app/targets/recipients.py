from email.utils import getaddresses


def recipient_addresses(recipient: str) -> list[str]:
    addresses: list[str] = []
    for _, address in getaddresses([recipient]):
        addresses.append(address)
    return addresses
