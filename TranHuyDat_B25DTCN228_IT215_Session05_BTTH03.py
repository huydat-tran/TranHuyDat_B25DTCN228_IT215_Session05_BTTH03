from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
import datetime

app = FastAPI()


class RoomStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    IN_USE = "IN_USE"
    MAINTENANCE = "MAINTENANCE"


class TimeSlot(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    EVENING = "EVENING"


class RoomCreate(BaseModel):
    code: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    capacity: int = Field(..., gt=0)
    status: RoomStatus


class RoomBookingCreate(BaseModel):
    room_id: int
    class_name: str = Field(..., min_length=1)
    student_count: int = Field(..., gt=0)
    date: datetime.date
    slot: TimeSlot


rooms_db = [
    {
        "id": 1,
        "code": "R101",
        "name": "Room 101",
        "capacity": 30,
        "status": "AVAILABLE",
    },
    {
        "id": 2,
        "code": "R102",
        "name": "Room 102",
        "capacity": 20,
        "status": "AVAILABLE",
    },
    {
        "id": 3,
        "code": "R103",
        "name": "Room 103",
        "capacity": 40,
        "status": "MAINTENANCE",
    },
]

bookings_db = [
    {
        "id": 1,
        "room_id": 1,
        "class_name": "Python Basic",
        "student_count": 25,
        "date": "2026-07-01",
        "slot": "MORNING",
    }
]


def get_room_by_id(room_id: int):
    return next((r for r in rooms_db if r.get("id") == room_id), None)


def get_room_by_code(code: str):
    return next((r for r in rooms_db if r.get("code").upper() == code.upper()), None)


def check_booking_conflict(room_id: int, date: datetime.date, slot: str):
    date_str = date.isoformat()
    return any(
        b.get("room_id") == room_id
        and b.get("date") == date_str
        and b.get("slot") == slot
        for b in bookings_db
    )


@app.post("/rooms", status_code=status.HTTP_201_CREATED)
def create_room(room: RoomCreate):
    if get_room_by_code(room.code):
        raise HTTPException(status_code=400, detail="Room code already exists")

    new_id = 1 if not rooms_db else max(r["id"] for r in rooms_db) + 1
    new_room = {"id": new_id, **room.model_dump()}
    rooms_db.append(new_room)

    return {"message": "Thêm phòng học thành công", "data": new_room}


@app.get("/rooms")
def get_all_rooms(
    keyword: Optional[str] = None,
    status: Optional[RoomStatus] = None,
    min_capacity: Optional[int] = Query(None, gt=0),
):
    filtered_rooms = rooms_db

    if keyword:
        kw = keyword.lower().strip()
        filtered_rooms = [
            r
            for r in filtered_rooms
            if kw in r.get("code").lower() or kw in r.get("name").lower()
        ]

    if status:
        filtered_rooms = [r for r in filtered_rooms if r.get("status") == status.value]

    if min_capacity is not None:
        filtered_rooms = [
            r for r in filtered_rooms if r.get("capacity") >= min_capacity
        ]

    return {"message": "Danh sách phòng học", "data": filtered_rooms}


@app.get("/rooms/{room_id}")
def get_room(room_id: int):
    room = get_room_by_id(room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return {"message": "Thông tin phòng học", "data": room}


@app.put("/rooms/{room_id}")
def update_room(room_id: int, room_data: RoomCreate):
    target_room = get_room_by_id(room_id)
    if not target_room:
        raise HTTPException(status_code=404, detail="Room not found")

    is_duplicate_code = any(
        r.get("code").upper() == room_data.code.upper() and r.get("id") != room_id
        for r in rooms_db
    )
    if is_duplicate_code:
        raise HTTPException(status_code=400, detail="Room code already exists")

    target_room.update(room_data.model_dump())
    return {"message": "Cập nhật phòng thành công", "data": target_room}


@app.delete("/rooms/{room_id}")
def delete_room(room_id: int):
    target_room = get_room_by_id(room_id)
    if not target_room:
        raise HTTPException(status_code=404, detail="Room not found")

    rooms_db.remove(target_room)
    return {"message": "Xóa phòng thành công"}


@app.post("/room-bookings", status_code=status.HTTP_201_CREATED)
def create_booking(booking: RoomBookingCreate):
    target_room = get_room_by_id(booking.room_id)

    if not target_room:
        raise HTTPException(status_code=404, detail="Room not found")

    if target_room.get("status") != RoomStatus.AVAILABLE.value:
        raise HTTPException(status_code=400, detail="Room is not AVAILABLE for booking")

    if booking.student_count > target_room.get("capacity"):
        raise HTTPException(
            status_code=400,
            detail=f"Student count ({booking.student_count}) exceeds room capacity ({target_room.get('capacity')})",
        )

    if check_booking_conflict(booking.room_id, booking.date, booking.slot.value):
        raise HTTPException(
            status_code=400, detail="Room is already booked for this date and slot"
        )

    new_id = 1 if not bookings_db else max(b["id"] for b in bookings_db) + 1

    booking_dict = booking.model_dump()
    booking_dict["date"] = booking_dict["date"].isoformat()
    booking_dict["slot"] = booking_dict["slot"].value

    new_booking = {"id": new_id, **booking_dict}
    bookings_db.append(new_booking)

    return {"message": "Đặt lịch phòng thành công", "data": new_booking}


@app.get("/room-bookings")
def get_all_bookings():
    return {"message": "Danh sách lịch đặt phòng", "data": bookings_db}
