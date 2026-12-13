
from app.core.config import settings

from app.core.security import is_valid_otp_format


class OTPDeliveryError(Exception):
    pass


# ==========================================
# Development-only simulated delivery
# ==========================================

def deliver_otp(
    *,
    otp: str,
    challenge_id: str,
) -> None:

    if not is_valid_otp_format(otp):

        raise OTPDeliveryError(
            "Invalid OTP delivery format."
        )

    if (
        settings.is_development
        and settings.OTP_SIMULATION_ENABLED
    ):

        print(
            "\n"
            "========================================\n"
            " DEVELOPMENT OTP SIMULATION\n"
            "========================================\n"
            f"Challenge ID: {challenge_id}\n"
            f"OTP: {otp}\n"
            "Fictional accounts only.\n"
            "========================================\n"
        )

        return

    raise OTPDeliveryError(
        "A real OTP delivery provider "
        "has not been configured."
    )
