"""Localize known device errors using stable IDs and retain diagnostic details."""

import logging

from fido2.ctap import CtapError
from nitrokey.nk3.secrets_app import SecretsAppException, SecretsAppExceptionID
from nitrokey.trussed.updates import Warning

from nitrokeyapp.i18n import tr

logger = logging.getLogger(__name__)


def localize_error(exc: BaseException) -> str:
    message = None
    if isinstance(exc, CtapError):
        message = _ctap_message(exc)
    elif isinstance(exc, SecretsAppException):
        message = _secrets_message(exc)
    if message is not None:
        logger.warning("%s: %s", type(exc).__name__, exc)
        return message
    # Keep unknown failures diagnosable, even if the SDK adds new error codes.
    return str(exc) or type(exc).__name__


def _ctap_message(exc: CtapError) -> str | None:
    error = CtapError.ERR
    code = exc.code
    if code == error.PIN_INVALID:
        return tr("The FIDO2 PIN is incorrect.")
    if code == error.PIN_BLOCKED:
        return tr("The FIDO2 PIN is blocked.")
    if code == error.PIN_AUTH_BLOCKED:
        return tr("FIDO2 PIN authentication is temporarily blocked. Reconnect the Nitrokey.")
    if code == error.PIN_AUTH_INVALID:
        return tr("FIDO2 PIN authentication failed.")
    if code == error.PIN_NOT_SET:
        return tr("No FIDO2 PIN is configured.")
    if code == error.PIN_POLICY_VIOLATION:
        return tr("The new PIN does not meet the device's PIN requirements.")
    if code in (error.PIN_TOKEN_EXPIRED, error.PUAT_REQUIRED):
        return tr("FIDO2 PIN authentication is required again.")
    if code == error.NO_CREDENTIALS:
        return tr("No matching passkeys were found.")
    if code == error.KEY_STORE_FULL:
        return tr("The FIDO2 credential storage is full.")
    if code in (error.USER_ACTION_TIMEOUT, error.ACTION_TIMEOUT, error.TIMEOUT):
        return tr("The operation timed out. Please try again.")
    if code == error.UP_REQUIRED:
        return tr("Touch the Nitrokey to confirm the operation.")
    if code in (error.OPERATION_DENIED, error.NOT_ALLOWED, error.KEEPALIVE_CANCEL):
        return tr("The operation was denied or cancelled.")
    if code in (error.CHANNEL_BUSY, error.PROCESSING):
        return tr("The device is busy. Please try again.")
    if code == error.INVALID_CHANNEL:
        return tr("The FIDO2 communication channel is invalid. Reconnect the Nitrokey.")
    if code in (error.INVALID_COMMAND, error.UNSUPPORTED_ALGORITHM, error.UNSUPPORTED_OPTION):
        return tr("The requested operation is not supported by the device.")
    if code in (error.INVALID_PARAMETER, error.INVALID_LENGTH, error.INVALID_CBOR):
        return tr("The device rejected the supplied data.")
    return None


def _secrets_message(exc: SecretsAppException) -> str | None:
    try:
        code = exc.to_id()
    except ValueError:
        return None

    error = SecretsAppExceptionID
    if code == error.VerificationFailed:
        return tr("Verification failed. Check the PIN or code.")
    if code == error.OperationBlocked:
        return tr("The device blocked the requested operation.")
    if code == error.SecurityStatusNotSatisfied:
        return tr("Authentication is required before this operation.")
    if code == error.ConditionsOfUseNotSatisfied:
        return tr("The conditions for this operation were not met.")
    if code in (error.NotFound, error.KeyReferenceNotFound):
        return tr("The credential was not found on the device.")
    if code == error.NotEnoughMemory:
        return tr("There is not enough space left on the device.")
    if code in (error.IncorrectDataParameter, error.WrongLength, error.IncorrectP1OrP2Parameter):
        return tr("The device rejected the supplied data.")
    if code in (
        error.FunctionNotSupported,
        error.InstructionNotSupportedOrInvalid,
        error.ClassNotSupported,
    ):
        return tr("The requested operation is not supported by the device.")
    return None


def localize_update_warning(warning: Warning) -> str:
    """Preserve the SDK's warning meaning and release note links."""
    logger.warning("Firmware update warning %s: %s", warning.value, warning.message)
    if warning == Warning.IFS_MIGRATION_V2:
        return tr(
            "Not enough space on the internal filesystem to perform the firmware update. "
            "See the release notes for more information: {url}"
        ).format(url="https://github.com/Nitrokey/nitrokey-3-firmware/releases/tag/v1.8.2")
    if warning == Warning.MISSING_STATUS:
        return tr(
            "Could not determine the device state as the current firmware is too old. "
            "Please update to firmware version v1.3.1 first."
        )
    if warning == Warning.SDK_VERSION:
        return tr(
            "Your Nitrokey SDK version is outdated. Please update this program to the latest "
            "version and try again."
        )
    if warning == Warning.UPDATE_FROM_BOOTLOADER:
        return tr(
            "The current state of the device cannot be checked as it is already in bootloader "
            "mode. Please review the release notes at: {url}"
        ).format(url="https://github.com/Nitrokey/nitrokey-3-firmware/releases")
    return warning.message
