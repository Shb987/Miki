from pydantic import BaseModel,field_validator

# ==============================
# MODELS
# ==============================


class OTPRequest(BaseModel):
    mobile_number: str

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile_number(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 10 or not v.startswith(("6", "7", "8", "9")):
            raise ValueError("Invalid mobile number")
        return v

class OTPVerify(BaseModel):
    mobile_number: str
    otp: str

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile_number(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 10 or not v.startswith(("6", "7", "8", "9")):
            raise ValueError("Invalid mobile number")
        return v

    @field_validator("otp")
    @classmethod
    def validate_otp(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 6:
            raise ValueError("Invalid OTP format")
        return v

class UserTypeRequest(BaseModel):
    mobile_number: str
    usertype: str

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile_number(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 10 or not v.startswith(("6", "7", "8", "9")):
            raise ValueError("Invalid mobile number")
        return v

    @field_validator("usertype")
    @classmethod
    def validate_usertype(cls, v: str) -> str:
        allowed = {"parent", "student"}
        if v.lower() not in allowed:
            raise ValueError("usertype must be 'parent' or 'student'")
        return v.lower()

class StudentRegisterRequest(BaseModel):
    student_name: str
    dob: str  # YYYY-MM-DD
    student_class: str
    address: str
    guardian_name: str
    mobile_number: str

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile_number(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 10 or not v.startswith(("6", "7", "8", "9")):
            raise ValueError("Invalid mobile number")
        return v


def clean_mongo_doc(doc):
    """Convert ObjectId and other non-JSON types into str"""
    if not doc:
        return doc
    doc["_id"] = str(doc["_id"])
    return doc