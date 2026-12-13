from base64 import b64decode
from collections.abc import Callable

from kubernetes.client import CoreV1Api
from pydantic import SecretStr

CHECK_TYPE_LABEL = "cronwitness.ahmershah.dev/check-type"
type ReadCredential = Callable[[str, str, str, int], SecretStr]


class CredentialUnavailable(Exception):
    pass


def read_secret(
    api: CoreV1Api, namespace: str, name: str, key: str, check_type: str, timeout: int
) -> SecretStr:
    try:
        secret = api.read_namespaced_secret(name, namespace, _request_timeout=timeout)
        if (secret.metadata.labels or {}).get(CHECK_TYPE_LABEL) != check_type:
            raise CredentialUnavailable()
        encoded = (secret.data or {})[key]
        value = b64decode(encoded, validate=True).decode()
        if not value:
            raise CredentialUnavailable()
    except Exception:
        raise CredentialUnavailable() from None
    return SecretStr(value)
