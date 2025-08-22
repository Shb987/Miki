from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator
from datetime import datetime, timedelta, timezone
import random
from database import db  # <- make sure Mongo client is tz_aware=True
import random, uuid
from typing import Optional
from bson import ObjectId
from models import OTPRequest,OTPVerify,UserTypeRequest,StudentRegisterRequest,clean_mongo_doc

app = FastAPI()

# ==============================
# Custom validation error handler
# ==============================
@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    status_code = 400
    return JSONResponse(
        status_code=status_code,
        content={"status_code": status_code, "message": exc.errors()[0].get("msg", "Invalid input")},
    )

# ==============================
# MODELS
# ==============================
# class OTPRequest(BaseModel):
#     mobile_number: str

#     @field_validator("mobile_number")
#     @classmethod
#     def validate_mobile_number(cls, v: str) -> str:
#         if not v.isdigit() or len(v) != 10 or not v.startswith(("6", "7", "8", "9")):
#             raise ValueError("Invalid mobile number")
#         return v

# class OTPVerify(BaseModel):
#     mobile_number: str
#     otp: str

#     @field_validator("mobile_number")
#     @classmethod
#     def validate_mobile_number(cls, v: str) -> str:
#         if not v.isdigit() or len(v) != 10 or not v.startswith(("6", "7", "8", "9")):
#             raise ValueError("Invalid mobile number")
#         return v

#     @field_validator("otp")
#     @classmethod
#     def validate_otp(cls, v: str) -> str:
#         if not v.isdigit() or len(v) != 6:
#             raise ValueError("Invalid OTP format")
#         return v

# class UserTypeRequest(BaseModel):
#     mobile_number: str
#     usertype: str

#     @field_validator("mobile_number")
#     @classmethod
#     def validate_mobile_number(cls, v: str) -> str:
#         if not v.isdigit() or len(v) != 10 or not v.startswith(("6", "7", "8", "9")):
#             raise ValueError("Invalid mobile number")
#         return v

#     @field_validator("usertype")
#     @classmethod
#     def validate_usertype(cls, v: str) -> str:
#         allowed = {"parent", "student"}
#         if v.lower() not in allowed:
#             raise ValueError("usertype must be 'parent' or 'student'")
#         return v.lower()

# class StudentRegisterRequest(BaseModel):
#     student_name: str
#     dob: str  # YYYY-MM-DD
#     student_class: str
#     address: str
#     guardian_name: str
#     mobile_number: str

#     @field_validator("mobile_number")
#     @classmethod
#     def validate_mobile_number(cls, v: str) -> str:
#         if not v.isdigit() or len(v) != 10 or not v.startswith(("6", "7", "8", "9")):
#             raise ValueError("Invalid mobile number")
#         return v


# def clean_mongo_doc(doc):
#     """Convert ObjectId and other non-JSON types into str"""
#     if not doc:
#         return doc
#     doc["_id"] = str(doc["_id"])
#     return doc

# ==============================
# CONFIG
# ==============================
OTP_EXPIRY_MINUTES = 1
IST = timezone(timedelta(hours=5, minutes=30))  # for user-facing display

# ==============================
# ROUTES
# ==============================
@app.post("/send-otp")
async def send_otp(data: OTPRequest):
    otp = str(random.randint(100000, 999999))
    now = datetime.now(timezone.utc)  # store UTC
    expiry_time = now + timedelta(minutes=OTP_EXPIRY_MINUTES)

    # Check if mobile number exists
    record = await db.otps.find_one({"mobile_number": data.mobile_number})

    update_data = {
        "otp": otp,
        "created_at": now,
        "expiry": expiry_time,
    }

    # If user does not exist, add usertype = None
    if not record:
        update_data["usertype"] = None

    await db.otps.update_one(
        {"mobile_number": data.mobile_number},
        {"$set": update_data},
        upsert=True
    )

    return {"status_code": 200, "message": "OTP generated", "otp": otp}

@app.post("/Student-send-otp")
async def Student_send_otp(data: OTPRequest):
    otp = str(random.randint(100000, 999999))
    now = datetime.now(timezone.utc)  # store UTC
    expiry_time = now + timedelta(minutes=OTP_EXPIRY_MINUTES)

    # Check if mobile number exists
    record = await db.otps.find_one({"mobile_number": data.mobile_number})

    update_data = {
        "otp": otp,
        "created_at": now,
        "expiry": expiry_time,
    }

    # If user does not exist, add usertype = None
    if not record:
        update_data["usertype"] = 'Student'

    await db.otps.update_one(
        {"mobile_number": data.mobile_number},
        {"$set": update_data},
        upsert=True
    )

    return {"status_code": 200, "message": "OTP generated", "otp": otp}

@app.post("/verify-otp")
async def verify_otp(data: OTPVerify):
    record = await db.otps.find_one({"mobile_number": data.mobile_number})

    if not record:
        return {"status_code": 400, "message": "OTP not found"}

    expiry_time = record.get("expiry")

    # Force to UTC if Mongo stored as naive
    if expiry_time.tzinfo is None:
        expiry_time = expiry_time.replace(tzinfo=timezone.utc)

    if expiry_time < datetime.now(timezone.utc):
        return {"status_code": 400, "message": "OTP expired"}

    if record.get("otp") != data.otp:
        return {"status_code": 400, "message": "Invalid OTP"}

    return {"status_code": 200, 
            "message": "OTP verified successfully",
            "usertype": record.get("usertype")  # 👈 include in response
}


@app.post("/set-usertype")
async def set_usertype(data: UserTypeRequest):
    record = await db.otps.find_one({"mobile_number": data.mobile_number})
    if not record:
        return {"status_code": 400, "message": "User not found"}

    await db.otps.update_one(
        {"mobile_number": data.mobile_number},
        {"$set": {"usertype": data.usertype}}
    )
    await db.usertable.update_one(
        {"mobile_number": data.mobile_number},
        {"$set": {"usertype": data.usertype}}
    )

    return {
        "status_code": 200,
        "message": f"Usertype set to {data.usertype}"
    }


@app.post("/register-student")
async def register_student(data: StudentRegisterRequest):
    # generate unique student_id
    student_id = str(uuid.uuid4())

    # Insert student details
    await db.students.insert_one({
        "student_id": student_id,
        "student_name": data.student_name,
        "dob": data.dob,
        "student_class": data.student_class,
        "address": data.address,
        "guardian_name": data.guardian_name,
        "created_at": datetime.now(timezone.utc)
    })

    # Link parent number with student_id
    await db.usertable.update_one(
        {"mobile_number": data.mobile_number},
        {"$addToSet": {"student_ids": student_id}},  # add without duplicates
        upsert=True
    )

    return {
        "status_code": 200,
        "message": "Student registered successfully",
        "student_id": student_id
    }

# @app.post("/switch_register-student")
# async def switch_register_student(data: StudentRegisterRequest):

from fastapi import Query

@app.get("/parent")
async def get_parent_details(mobile_number: str = Query(..., description="The mobile number of the parent")):
    user_record = await db.usertable.find_one({"mobile_number": mobile_number})
    if not user_record:
        return {"status_code": 404, "message": "Parent not found"}

    student_ids = user_record.get("student_ids", [])
    students = []
    if student_ids:
        cursor = db.students.find({"student_id": {"$in": student_ids}})
        students = [clean_mongo_doc(doc) for doc in await cursor.to_list(length=None)]

    return {
        "status_code": 200,
        "parent_number": mobile_number,
        "students": students
    }

@app.post("/switch-user/send-otp")
async def switch_user_send_otp(data: OTPRequest):
    """
    Step 1: Send OTP for switching to student user
    """
    return await Student_send_otp(data)

@app.post("/switch-user/verify")
async def switch_user_verify(data: OTPVerify):
    """
    Step 2: Verify OTP and switch user (always student)
    """
    verify_result = await verify_otp(data)
    if verify_result["status_code"] != 200:
        return verify_result  # OTP failed

    return {
        "status_code": 200,
        "message": "Switched to student successfully",
        "usertype": "student"
    }