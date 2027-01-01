import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, Boolean
from sqlalchemy.orm import relationship
from database import Base


class RoleLevel(str, enum.Enum):
    PRESIDENT = "PRESIDENT"                         # Ikulu (Ngazi ya Taifa)
    MINISTER = "MINISTER"                           # Waziri
    COMMISSIONER_GENERAL = "COMMISSIONER_GENERAL"   # Kamishna Mkuu (TRA)
    COMMISSIONER = "COMMISSIONER"                   # Kamishna wa Idara
    DEPUTY_COMMISSIONER = "DEPUTY_COMMISSIONER"     # Kamishna Msaidizi
    DIRECTOR = "DIRECTOR"                           # Mkurugenzi / Mkuu wa Idara HQ
    REGIONAL_MANAGER = "REGIONAL_MANAGER"           # Meneja wa Mkoa
    DISTRICT_MANAGER = "DISTRICT_MANAGER"           # Meneja wa Wilaya
    STAFF = "STAFF"                                 # Mtumishi / Mfanyakazi


class BroadcastType(str, enum.Enum):
    MESSAGE = "MESSAGE"
    LIVE_VIDEO = "LIVE_VIDEO"


class Institution(Base):
    __tablename__ = "institutions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, nullable=False)   # Mfano: Tanzania Revenue Authority
    code = Column(String(30), unique=True, nullable=False)    # Mfano: TRA, IKULU, WIZARA_FEDHA

    departments = relationship("Department", back_populates="institution")
    users = relationship("User", back_populates="institution")


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)                # Mfano: Kodi za Ndani (DRD), Forodha
    code = Column(String(50), nullable=False)                 # Mfano: DRD, CUSTOMS, ICT
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)

    institution = relationship("Institution", back_populates="departments")
    users = relationship("User", back_populates="department")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    employee_id = Column(String(50), unique=True, index=True, nullable=False)
    role = Column(Enum(RoleLevel), nullable=False, default=RoleLevel.STAFF)
    region = Column(String(100), nullable=True)               # Mfano: Dar es Salaam, Kigoma, Arusha
    district = Column(String(100), nullable=True)             # Mfano: Kigamboni, Buhigwe

    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    institution = relationship("Institution", back_populates="users")
    department = relationship("Department", back_populates="users")


class Broadcast(Base):
    __tablename__ = "broadcasts"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)

    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=True)
    broadcast_type = Column(Enum(BroadcastType), default=BroadcastType.MESSAGE)
    live_room_url = Column(String(500), nullable=True)        # Link ya LiveKit/Agora/WebRTC
    is_live = Column(Boolean, default=False)

    # Targeting Filters (Null = Wote ndani ya taasisi)
    target_role = Column(Enum(RoleLevel), nullable=True)      # Mfano: COMMISSIONER pekee au REGIONAL_MANAGER
    target_department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    target_region = Column(String(100), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
