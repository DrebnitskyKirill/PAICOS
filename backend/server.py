from fastapi import FastAPI, APIRouter, HTTPException, Depends
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
from enum import Enum
import json
from typing import Literal


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="PAICOS - Personal AI Chief of Staff", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Enums for various statuses
class TaskStatus(str, Enum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ActionType(str, Enum):
    CALENDAR = "calendar"
    EMAIL = "email"
    TASK_MANAGEMENT = "task_management"
    TRAVEL = "travel"
    BANKING = "banking"

class PermissionLevel(str, Enum):
    READ = "read"
    WRITE = "write"
    ADMIN = "admin"

class BookingStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

class TravelType(str, Enum):
    FLIGHT = "flight"
    HOTEL = "hotel"
    PACKAGE = "package"


# Pydantic Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    preferences: Dict[str, Any] = Field(default_factory=dict)

class UserCreate(BaseModel):
    email: str
    name: str

class ServicePermission(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    service_name: str  # "google_calendar", "gmail", "notion", etc.
    permission_level: PermissionLevel
    granted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True

class ServicePermissionCreate(BaseModel):
    service_name: str
    permission_level: PermissionLevel

class TaskAction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    action_type: ActionType
    description: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    estimated_duration: Optional[int] = None  # in seconds
    
class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    description: str
    status: TaskStatus = TaskStatus.PLANNED
    actions: List[TaskAction] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    requires_confirmation: bool = True

class TaskCreate(BaseModel):
    user_id: str
    title: str
    description: str
    requires_confirmation: bool = True

class AuditLog(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    action: str
    service: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    success: bool = True
    error_message: Optional[str] = None

class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    session_id: str
    message: str
    response: Optional[str] = None
    task_generated: Optional[str] = None  # Task ID if a task was created
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatMessageCreate(BaseModel):
    user_id: str
    session_id: str
    message: str

class AIResponse(BaseModel):
    response: str
    task_plan: Optional[Dict[str, Any]] = None
    requires_confirmation: bool = True
    suggested_actions: List[str] = Field(default_factory=list)

# Travel Booking Models
class FlightSearch(BaseModel):
    departure_city: str
    arrival_city: str
    departure_date: str  # YYYY-MM-DD
    return_date: Optional[str] = None
    passengers: int = 1
    class_type: Literal["economy", "business", "first"] = "economy"

class HotelSearch(BaseModel):
    city: str
    checkin_date: str  # YYYY-MM-DD
    checkout_date: str  # YYYY-MM-DD
    guests: int = 1
    rooms: int = 1
    min_rating: Optional[int] = None

class FlightOption(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    airline: str
    flight_number: str
    departure_airport: str
    arrival_airport: str
    departure_time: str
    arrival_time: str
    duration: str
    price: float
    currency: str = "RUB"
    available_seats: int
    class_type: str

class HotelOption(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    rating: float
    address: str
    price_per_night: float
    currency: str = "RUB"
    amenities: List[str] = Field(default_factory=list)
    available_rooms: int
    room_type: str

class TravelBooking(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    booking_type: TravelType
    status: BookingStatus = BookingStatus.PENDING
    
    # Flight specific
    flight_id: Optional[str] = None
    airline: Optional[str] = None
    flight_number: Optional[str] = None
    departure_airport: Optional[str] = None
    arrival_airport: Optional[str] = None
    departure_time: Optional[str] = None
    arrival_time: Optional[str] = None
    
    # Hotel specific  
    hotel_id: Optional[str] = None
    hotel_name: Optional[str] = None
    hotel_address: Optional[str] = None
    checkin_date: Optional[str] = None
    checkout_date: Optional[str] = None
    room_type: Optional[str] = None
    
    # Common
    passengers_guests: int = 1
    total_price: float
    currency: str = "RUB"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
class BookingCreate(BaseModel):
    booking_type: TravelType
    flight_id: Optional[str] = None
    hotel_id: Optional[str] = None
    passengers_guests: int = 1

class ServiceIntegration(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    display_name: str
    description: str
    is_active: bool = True
    mock_data: Optional[Dict[str, Any]] = Field(default_factory=dict)

# Mock Service Data
MOCK_SERVICES = {
    "google_calendar": {
        "name": "google_calendar",
        "display_name": "Google Calendar",
        "description": "Управление календарем и событиями",
        "mock_data": {
            "events": [
                {
                    "id": "event_1",
                    "title": "Встреча с командой",
                    "start": "2024-12-20T10:00:00Z",
                    "end": "2024-12-20T11:00:00Z",
                    "description": "Еженедельная встреча команды"
                },
                {
                    "id": "event_2", 
                    "title": "Презентация проекта",
                    "start": "2024-12-21T14:00:00Z",
                    "end": "2024-12-21T15:30:00Z",
                    "description": "Презентация нового проекта для клиентов"
                }
            ]
        }
    },
    "gmail": {
        "name": "gmail",
        "display_name": "Gmail",
        "description": "Управление электронной почтой",
        "mock_data": {
            "emails": [
                {
                    "id": "email_1",
                    "from": "client@example.com",
                    "subject": "Подтверждение встречи",
                    "body": "Подтверждаю встречу на завтра в 14:00",
                    "received_at": "2024-12-19T16:30:00Z"
                },
                {
                    "id": "email_2",
                    "from": "booking@hotel.com", 
                    "subject": "Бронирование отеля подтверждено",
                    "body": "Ваше бронирование в отеле Marriott подтверждено на 25-27 декабря",
                    "received_at": "2024-12-19T12:15:00Z"
                }
            ]
        }
    },
    "notion": {
        "name": "notion",
        "display_name": "Notion",
        "description": "Управление задачами и заметками",
        "mock_data": {
            "tasks": [
                {
                    "id": "task_1",
                    "title": "Подготовить презентацию",
                    "status": "В работе",
                    "priority": "Высокий",
                    "due_date": "2024-12-21T12:00:00Z"
                },
                {
                    "id": "task_2",
                    "title": "Обзор конкурентов",
                    "status": "Не начато",
                    "priority": "Средний",
                    "due_date": "2024-12-23T17:00:00Z"
                }
            ]
        }
    },
    "travel_api": {
        "name": "travel_api",
        "display_name": "Travel Booking",
        "description": "Поиск и бронирование путешествий",
        "mock_data": {
            "flights": [
                {
                    "id": "flight_1",
                    "airline": "Аэрофлот",
                    "flight_number": "SU1234", 
                    "departure_airport": "SVO",
                    "arrival_airport": "LED",
                    "departure_time": "2024-12-25T08:00:00Z",
                    "arrival_time": "2024-12-25T09:30:00Z",
                    "duration": "1ч 30м",
                    "price": 8500.0,
                    "currency": "RUB",
                    "available_seats": 15,
                    "class_type": "economy"
                },
                {
                    "id": "flight_2",
                    "airline": "S7 Airlines",
                    "flight_number": "S7891",
                    "departure_airport": "SVO", 
                    "arrival_airport": "LED",
                    "departure_time": "2024-12-25T14:00:00Z",
                    "arrival_time": "2024-12-25T15:30:00Z",
                    "duration": "1ч 30м",
                    "price": 9200.0,
                    "currency": "RUB",
                    "available_seats": 8,
                    "class_type": "economy"
                },
                {
                    "id": "flight_3",
                    "airline": "Аэрофлот",
                    "flight_number": "SU567",
                    "departure_airport": "SVO",
                    "arrival_airport": "AER", 
                    "departure_time": "2024-12-26T10:30:00Z",
                    "arrival_time": "2024-12-26T12:45:00Z",
                    "duration": "2ч 15м", 
                    "price": 12500.0,
                    "currency": "RUB",
                    "available_seats": 22,
                    "class_type": "economy"
                }
            ],
            "hotels": [
                {
                    "id": "hotel_1",
                    "name": "Гранд Отель Европа",
                    "rating": 5.0,
                    "address": "ул. Михайловская, 1/7, Санкт-Петербург",
                    "price_per_night": 15000.0,
                    "currency": "RUB",
                    "amenities": ["WiFi", "Завтрак", "Спа", "Фитнес-центр", "Ресторан"],
                    "available_rooms": 5,
                    "room_type": "Стандартный номер"
                },
                {
                    "id": "hotel_2", 
                    "name": "Астория",
                    "rating": 4.8,
                    "address": "Исаакиевская площадь, 39, Санкт-Петербург", 
                    "price_per_night": 12000.0,
                    "currency": "RUB",
                    "amenities": ["WiFi", "Завтрак", "Ресторан", "Консьерж"],
                    "available_rooms": 3,
                    "room_type": "Номер делюкс"
                },
                {
                    "id": "hotel_3",
                    "name": "Сочи Марриотт Красная Поляна",
                    "rating": 4.6,
                    "address": "Красная Поляна, Эстосадок, Сочи",
                    "price_per_night": 8500.0,
                    "currency": "RUB", 
                    "amenities": ["WiFi", "Завтрак", "Бассейн", "Спа", "Лыжный сервис"],
                    "available_rooms": 12,
                    "room_type": "Горный номер"
                }
            ]
        }
    },
    "banking": {
        "name": "banking",
        "display_name": "Banking",
        "description": "Просмотр финансовых операций",
        "mock_data": {
            "transactions": [
                {
                    "id": "txn_1",
                    "amount": -1250.00,
                    "description": "Покупка в Apple Store",
                    "date": "2024-12-19T10:30:00Z",
                    "category": "Технологии"
                },
                {
                    "id": "txn_2",
                    "amount": -850.00,
                    "description": "Ужин в ресторане",
                    "date": "2024-12-18T19:45:00Z",
                    "category": "Рестораны"
                }
            ],
            "balance": 45280.50
        }
    }
}


# Helper functions for datetime serialization
def prepare_for_mongo(data):
    """Convert datetime objects to ISO strings for MongoDB storage"""
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
            elif isinstance(value, dict):
                data[key] = prepare_for_mongo(value)
            elif isinstance(value, list):
                data[key] = [prepare_for_mongo(item) if isinstance(item, dict) else item for item in value]
    return data

def parse_from_mongo(item):
    """Parse datetime strings back to datetime objects"""
    if isinstance(item, dict):
        for key, value in item.items():
            if key in ['created_at', 'updated_at', 'completed_at', 'granted_at', 'timestamp'] and isinstance(value, str):
                try:
                    item[key] = datetime.fromisoformat(value.replace('Z', '+00:00'))
                except ValueError:
                    pass
            elif isinstance(value, dict):
                item[key] = parse_from_mongo(value)
            elif isinstance(value, list):
                item[key] = [parse_from_mongo(subitem) if isinstance(subitem, dict) else subitem for subitem in value]
    return item


# API Routes

# User Management
@api_router.post("/users", response_model=User)
async def create_user(user_data: UserCreate):
    user_dict = user_data.dict()
    user_obj = User(**user_dict)
    await db.users.insert_one(prepare_for_mongo(user_obj.dict()))
    
    # Create audit log
    audit = AuditLog(
        user_id=user_obj.id,
        action="user_created",
        details={"email": user_obj.email}
    )
    await db.audit_logs.insert_one(prepare_for_mongo(audit.dict()))
    
    return user_obj

@api_router.get("/users/{user_id}", response_model=User)
async def get_user(user_id: str):
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return User(**parse_from_mongo(user))

# Permissions Management
@api_router.post("/users/{user_id}/permissions", response_model=ServicePermission)
async def grant_permission(user_id: str, permission_data: ServicePermissionCreate):
    # Check if user exists
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    permission_dict = permission_data.dict()
    permission_dict["user_id"] = user_id
    permission_obj = ServicePermission(**permission_dict)
    
    await db.permissions.insert_one(prepare_for_mongo(permission_obj.dict()))
    
    # Create audit log
    audit = AuditLog(
        user_id=user_id,
        action="permission_granted",
        service=permission_data.service_name,
        details={"level": permission_data.permission_level}
    )
    await db.audit_logs.insert_one(prepare_for_mongo(audit.dict()))
    
    return permission_obj

@api_router.get("/users/{user_id}/permissions", response_model=List[ServicePermission])
async def get_user_permissions(user_id: str):
    permissions = await db.permissions.find({"user_id": user_id, "is_active": True}).to_list(1000)
    return [ServicePermission(**parse_from_mongo(perm)) for perm in permissions]

# Services Management  
@api_router.get("/services", response_model=List[ServiceIntegration])
async def get_available_services():
    services = []
    for service_id, service_data in MOCK_SERVICES.items():
        service = ServiceIntegration(
            name=service_data["name"],
            display_name=service_data["display_name"],
            description=service_data["description"],
            mock_data=service_data["mock_data"]
        )
        services.append(service)
    return services

# Tasks Management
@api_router.post("/tasks", response_model=Task)
async def create_task(task_data: TaskCreate):
    task_dict = task_data.dict()
    task_obj = Task(**task_dict)
    await db.tasks.insert_one(prepare_for_mongo(task_obj.dict()))
    
    # Create audit log
    audit = AuditLog(
        user_id=task_data.user_id,
        action="task_created",
        details={"task_id": task_obj.id, "title": task_obj.title}
    )
    await db.audit_logs.insert_one(prepare_for_mongo(audit.dict()))
    
    return task_obj

@api_router.get("/users/{user_id}/tasks", response_model=List[Task])
async def get_user_tasks(user_id: str, status: Optional[TaskStatus] = None):
    query = {"user_id": user_id}
    if status:
        query["status"] = status.value
    
    tasks = await db.tasks.find(query).to_list(1000)
    return [Task(**parse_from_mongo(task)) for task in tasks]

@api_router.put("/tasks/{task_id}/status")
async def update_task_status(task_id: str, status: TaskStatus):
    update_data = {"status": status.value, "updated_at": datetime.now(timezone.utc).isoformat()}
    if status == TaskStatus.COMPLETED:
        update_data["completed_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.tasks.update_one({"id": task_id}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return {"success": True}

# Chat and AI Processing
@api_router.post("/chat", response_model=AIResponse)
async def process_chat_message(message_data: ChatMessageCreate):
    try:
        # Import AI integration
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        # Initialize Claude Sonnet 4
        chat = LlmChat(
            api_key=os.environ.get('EMERGENT_LLM_KEY'),
            session_id=message_data.session_id,
            system_message="""Ты PAICOS - Персональный AI Chief of Staff. 
            Ты помогаешь пользователю управлять его цифровой жизнью через интеграции с различными сервисами.
            
            Доступные сервисы:
            - Google Calendar: управление событиями и встречами
            - Gmail: чтение и отправка писем  
            - Notion: управление задачами и заметками
            - Travel API: поиск и бронирование путешествий (рейсы, отели)
            - Banking: просмотр финансовых операций (только чтение)
            
            Особенности Travel API:
            - Поддерживает поиск рейсов между городами (Москва-СПБ, Москва-Сочи)
            - Поиск отелей в популярных городах
            - Создание бронирований рейсов и отелей
            - Управление существующими бронированиями
            
            При получении запроса о путешествиях:
            1. Определи тип запроса (поиск рейса/отеля, бронирование)
            2. Извлеки детали: города, даты, количество пассажиров/гостей
            3. Предложи конкретные действия с Travel API
            4. Проинформируй о необходимых разрешениях
            
            При получении запроса пользователя:
            1. Проанализируй намерение 
            2. Определи какие сервисы нужны
            3. Разбей задачу на атомарные действия
            4. Предложи план выполнения
            5. Спроси подтверждение у пользователя если нужно
            
            Отвечай на русском языке. Будь helpful и proactive."""
        ).with_model("anthropic", "claude-3-7-sonnet-20250219")
        
        # Send message to AI
        user_message = UserMessage(text=message_data.message)
        ai_response = await chat.send_message(user_message)
        
        # Save chat message
        chat_msg = ChatMessage(
            user_id=message_data.user_id,
            session_id=message_data.session_id,
            message=message_data.message,
            response=ai_response
        )
        await db.chat_messages.insert_one(prepare_for_mongo(chat_msg.dict()))
        
        # Create audit log
        audit = AuditLog(
            user_id=message_data.user_id,
            action="chat_processed",
            details={"session_id": message_data.session_id, "message_length": len(message_data.message)}
        )
        await db.audit_logs.insert_one(prepare_for_mongo(audit.dict()))
        
        return AIResponse(
            response=ai_response,
            requires_confirmation=True,
            suggested_actions=["Проверить календарь", "Отправить email", "Создать задачу"]
        )
        
    except Exception as e:
        logging.error(f"Error processing chat: {str(e)}")
        return AIResponse(
            response="Извините, произошла ошибка при обработке вашего сообщения. Попробуйте еще раз.",
            requires_confirmation=False,
            suggested_actions=[]
        )

# Mock Service Actions
@api_router.get("/services/{service_name}/data")
async def get_service_data(service_name: str, user_id: str):
    if service_name not in MOCK_SERVICES:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Check permissions
    permission = await db.permissions.find_one({
        "user_id": user_id,
        "service_name": service_name,
        "is_active": True
    })
    if not permission:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    return MOCK_SERVICES[service_name]["mock_data"]

# Audit Logs
@api_router.get("/users/{user_id}/audit", response_model=List[AuditLog])
async def get_audit_logs(user_id: str, limit: int = 100):
    logs = await db.audit_logs.find({"user_id": user_id}).sort("timestamp", -1).limit(limit).to_list(limit)
    return [AuditLog(**parse_from_mongo(log)) for log in logs]

# Travel Booking APIs

@api_router.post("/travel/flights/search", response_model=List[FlightOption])
async def search_flights(search_params: FlightSearch, user_id: str):
    # Check permissions
    permission = await db.permissions.find_one({
        "user_id": user_id,
        "service_name": "travel_api",
        "is_active": True
    })
    if not permission:
        raise HTTPException(status_code=403, detail="Travel API permission required")
    
    # Mock flight search - in real implementation would call external API
    flights = MOCK_SERVICES["travel_api"]["mock_data"]["flights"]
    
    # Simple filtering by destination (mock logic)
    filtered_flights = []
    for flight in flights:
        # Mock search logic - check if departure matches
        if (search_params.departure_city.upper() in ["MOW", "MOSCOW", "SVO"] and 
            search_params.arrival_city.upper() in ["LED", "SPB", "PETERSBURG"] and 
            flight["departure_airport"] == "SVO" and flight["arrival_airport"] == "LED") or \
           (search_params.departure_city.upper() in ["MOW", "MOSCOW", "SVO"] and 
            search_params.arrival_city.upper() in ["SOCHI", "AER"] and 
            flight["departure_airport"] == "SVO" and flight["arrival_airport"] == "AER"):
            
            filtered_flights.append(FlightOption(**flight))
    
    # Create audit log
    audit = AuditLog(
        user_id=user_id,
        action="flight_search",
        service="travel_api",
        details={
            "from": search_params.departure_city,
            "to": search_params.arrival_city,
            "date": search_params.departure_date,
            "results_count": len(filtered_flights)
        }
    )
    await db.audit_logs.insert_one(prepare_for_mongo(audit.dict()))
    
    return filtered_flights

@api_router.post("/travel/hotels/search", response_model=List[HotelOption])
async def search_hotels(search_params: HotelSearch, user_id: str):
    # Check permissions
    permission = await db.permissions.find_one({
        "user_id": user_id,
        "service_name": "travel_api",
        "is_active": True
    })
    if not permission:
        raise HTTPException(status_code=403, detail="Travel API permission required")
    
    # Mock hotel search
    hotels = MOCK_SERVICES["travel_api"]["mock_data"]["hotels"]
    
    # Simple filtering by city (mock logic)
    filtered_hotels = []
    for hotel in hotels:
        if (search_params.city.upper() in ["SPB", "PETERSBURG", "САНКТ-ПЕТЕРБУРГ"] and 
            "Санкт-Петербург" in hotel["address"]) or \
           (search_params.city.upper() in ["SOCHI", "СОЧИ"] and 
            "Сочи" in hotel["address"]):
            
            # Filter by rating if specified
            if search_params.min_rating is None or hotel["rating"] >= search_params.min_rating:
                filtered_hotels.append(HotelOption(**hotel))
    
    # Create audit log
    audit = AuditLog(
        user_id=user_id,
        action="hotel_search", 
        service="travel_api",
        details={
            "city": search_params.city,
            "checkin": search_params.checkin_date,
            "checkout": search_params.checkout_date,
            "results_count": len(filtered_hotels)
        }
    )
    await db.audit_logs.insert_one(prepare_for_mongo(audit.dict()))
    
    return filtered_hotels

@api_router.post("/travel/bookings", response_model=TravelBooking)
async def create_booking(booking_data: BookingCreate, user_id: str):
    # Check permissions
    permission = await db.permissions.find_one({
        "user_id": user_id,
        "service_name": "travel_api",
        "permission_level": {"$in": ["write", "admin"]},
        "is_active": True
    })
    if not permission:
        raise HTTPException(status_code=403, detail="Travel API write permission required")
    
    # Get flight/hotel details from mock data
    booking_dict = booking_data.dict()
    booking_dict["user_id"] = user_id
    
    if booking_data.booking_type == TravelType.FLIGHT and booking_data.flight_id:
        # Find flight details
        flights = MOCK_SERVICES["travel_api"]["mock_data"]["flights"]
        flight = next((f for f in flights if f["id"] == booking_data.flight_id), None)
        if not flight:
            raise HTTPException(status_code=404, detail="Flight not found")
        
        booking_dict.update({
            "airline": flight["airline"],
            "flight_number": flight["flight_number"], 
            "departure_airport": flight["departure_airport"],
            "arrival_airport": flight["arrival_airport"],
            "departure_time": flight["departure_time"],
            "arrival_time": flight["arrival_time"],
            "total_price": flight["price"] * booking_data.passengers_guests,
            "currency": flight["currency"]
        })
        
    elif booking_data.booking_type == TravelType.HOTEL and booking_data.hotel_id:
        # Find hotel details
        hotels = MOCK_SERVICES["travel_api"]["mock_data"]["hotels"]
        hotel = next((h for h in hotels if h["id"] == booking_data.hotel_id), None)
        if not hotel:
            raise HTTPException(status_code=404, detail="Hotel not found")
        
        # Calculate nights and total price (mock calculation)
        booking_dict.update({
            "hotel_name": hotel["name"],
            "hotel_address": hotel["address"],
            "room_type": hotel["room_type"], 
            "total_price": hotel["price_per_night"] * 2,  # Mock 2 nights
            "currency": hotel["currency"]
        })
    
    booking_obj = TravelBooking(**booking_dict)
    await db.travel_bookings.insert_one(prepare_for_mongo(booking_obj.dict()))
    
    # Create audit log
    audit = AuditLog(
        user_id=user_id,
        action="booking_created",
        service="travel_api", 
        details={
            "booking_id": booking_obj.id,
            "type": booking_data.booking_type,
            "price": booking_obj.total_price
        }
    )
    await db.audit_logs.insert_one(prepare_for_mongo(audit.dict()))
    
    return booking_obj

@api_router.get("/travel/bookings/{user_id}", response_model=List[TravelBooking])
async def get_user_bookings(user_id: str):
    bookings = await db.travel_bookings.find({"user_id": user_id}).to_list(100)
    return [TravelBooking(**parse_from_mongo(booking)) for booking in bookings]

@api_router.put("/travel/bookings/{booking_id}/cancel")
async def cancel_booking(booking_id: str, user_id: str):
    # Check if booking exists and belongs to user
    booking = await db.travel_bookings.find_one({"id": booking_id, "user_id": user_id})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Update booking status
    result = await db.travel_bookings.update_one(
        {"id": booking_id},
        {"$set": {"status": BookingStatus.CANCELLED, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Create audit log
    audit = AuditLog(
        user_id=user_id,
        action="booking_cancelled",
        service="travel_api",
        details={"booking_id": booking_id}
    )
    await db.audit_logs.insert_one(prepare_for_mongo(audit.dict()))
    
    return {"success": True, "message": "Booking cancelled successfully"}

# Health Check
@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()