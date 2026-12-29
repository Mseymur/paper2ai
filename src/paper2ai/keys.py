"""API keys, kept in the key store of the computer (Keychain, Credential Manager, Secret Service): never in a file of ours, a log
or a report. Where there is no store, a key lives only until the program ends."""
import os

import keyring
import keyring.errors

SERVICE = "paper2ai"
LONGEST = 500                # characters; a key is much shorter
_until_the_end = {}


def get(name, variable=""):
    """The key kept under `name`, else the one in the environment variable, else ""."""
    if name in _until_the_end:
        return _until_the_end[name]
    try:
        kept = keyring.get_password(SERVICE, name)
    except keyring.errors.KeyringError:
        kept = None
    return kept or os.environ.get(variable, "")


def keep(name, key):
    """True when the key store took it, False when it is kept only until the program ends."""
    try:
        keyring.set_password(SERVICE, name, key)
        _until_the_end.pop(name, None)
        return True
    except keyring.errors.KeyringError:
        _until_the_end[name] = key
        return False


def forget(name):
    _until_the_end.pop(name, None)
    try:
        keyring.delete_password(SERVICE, name)
    except keyring.errors.KeyringError:                 # there was none, or there is no store
        return


def is_plausible(key):
    """One word of plain signs: what gets into a header must not be able to end it."""
    return 0 < len(key) <= LONGEST and key.isascii() and key.isprintable() and " " not in key
