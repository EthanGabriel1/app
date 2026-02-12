from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
from bson import ObjectId
import random

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'medtech_quest')]

# JWT Configuration
SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production-12345')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Create the main app without a prefix
app = FastAPI(title="MedTech Quest API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== Pydantic Models ====================

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str
    avatar: Optional[str] = None  # base64 encoded image

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    currentLevel: int
    totalXp: int
    avatarId: Optional[str] = None
    currentHp: int
    maxHp: int

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class Subject(BaseModel):
    id: str
    name: str
    description: str

class Question(BaseModel):
    id: str
    subjectId: str
    text: str
    choices: List[str]
    correctAnswerIndex: int
    damagePoints: int = 10

class QuestionResponse(BaseModel):
    id: str
    subjectId: str
    text: str
    choices: List[str]
    damagePoints: int = 10

class AnswerSubmit(BaseModel):
    questionId: str
    selectedIndex: int

class AnswerResponse(BaseModel):
    correct: bool
    correctAnswerIndex: int
    damage: int

class BattleStart(BaseModel):
    subjectId: str

class BattleEnd(BaseModel):
    userId: str
    xpEarned: int
    isWin: bool

class LeaderboardEntry(BaseModel):
    name: str
    totalXp: int
    currentLevel: int
    avatarId: Optional[str] = None

class UpdateProfile(BaseModel):
    name: Optional[str] = None
    avatar: Optional[str] = None

# ==================== Helper Functions ====================

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def calculate_level(xp: int) -> int:
    """Calculate level based on XP. Each level requires 100 * level XP"""
    level = 1
    required_xp = 100
    total_required = 0
    
    while xp >= total_required + required_xp:
        total_required += required_xp
        level += 1
        required_xp = 100 * level
    
    return level

def user_to_response(user: dict) -> UserResponse:
    return UserResponse(
        id=str(user["_id"]),
        email=user["email"],
        name=user["name"],
        currentLevel=user.get("currentLevel", 1),
        totalXp=user.get("totalXp", 0),
        avatarId=user.get("avatarId"),
        currentHp=user.get("currentHp", 100),
        maxHp=user.get("maxHp", 100)
    )

# ==================== Routes ====================

@api_router.get("/")
async def root():
    return {"message": "MedTech Quest API v1.0"}

@api_router.post("/register", response_model=Token)
async def register(user_data: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create new user
    hashed_password = get_password_hash(user_data.password)
    new_user = {
        "email": user_data.email,
        "password": hashed_password,
        "name": user_data.name,
        "currentLevel": 1,
        "totalXp": 0,
        "avatarId": user_data.avatar,
        "currentHp": 100,
        "maxHp": 100,
        "createdAt": datetime.utcnow()
    }
    
    result = await db.users.insert_one(new_user)
    new_user["_id"] = result.inserted_id
    
    # Create token
    access_token = create_access_token(data={"sub": str(result.inserted_id)})
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=user_to_response(new_user)
    )

@api_router.post("/login", response_model=Token)
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    access_token = create_access_token(data={"sub": str(user["_id"])})
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=user_to_response(user)
    )

@api_router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return user_to_response(current_user)

@api_router.put("/profile", response_model=UserResponse)
async def update_profile(profile_data: UpdateProfile, current_user: dict = Depends(get_current_user)):
    update_data = {}
    if profile_data.name:
        update_data["name"] = profile_data.name
    if profile_data.avatar:
        update_data["avatarId"] = profile_data.avatar
    
    if update_data:
        await db.users.update_one(
            {"_id": current_user["_id"]},
            {"$set": update_data}
        )
        updated_user = await db.users.find_one({"_id": current_user["_id"]})
        return user_to_response(updated_user)
    
    return user_to_response(current_user)

@api_router.get("/subjects", response_model=List[Subject])
async def get_subjects():
    subjects = await db.subjects.find().to_list(100)
    return [Subject(
        id=str(s["_id"]),
        name=s["name"],
        description=s["description"]
    ) for s in subjects]

@api_router.post("/battle/start", response_model=List[QuestionResponse])
async def start_battle(battle_data: BattleStart, current_user: dict = Depends(get_current_user)):
    # Get 10 random questions for the subject
    questions = await db.questions.find({"subjectId": battle_data.subjectId}).to_list(1000)
    
    if len(questions) < 10:
        raise HTTPException(status_code=400, detail="Not enough questions for this subject")
    
    # Randomly select 10 questions
    selected_questions = random.sample(questions, 10)
    
    return [QuestionResponse(
        id=str(q["_id"]),
        subjectId=q["subjectId"],
        text=q["text"],
        choices=q["choices"],
        damagePoints=q.get("damagePoints", 10)
    ) for q in selected_questions]

@api_router.post("/battle/answer", response_model=AnswerResponse)
async def check_answer(answer: AnswerSubmit, current_user: dict = Depends(get_current_user)):
    question = await db.questions.find_one({"_id": ObjectId(answer.questionId)})
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    is_correct = answer.selectedIndex == question["correctAnswerIndex"]
    damage = question.get("damagePoints", 10)
    
    return AnswerResponse(
        correct=is_correct,
        correctAnswerIndex=question["correctAnswerIndex"],
        damage=damage
    )

@api_router.post("/battle/end", response_model=UserResponse)
async def end_battle(battle_data: BattleEnd, current_user: dict = Depends(get_current_user)):
    # Update user XP and level
    new_xp = current_user.get("totalXp", 0) + battle_data.xpEarned
    new_level = calculate_level(new_xp)
    
    # Reset HP if won, keep it if lost
    update_data = {
        "totalXp": new_xp,
        "currentLevel": new_level
    }
    
    if battle_data.isWin:
        update_data["currentHp"] = 100  # Reset HP on win
    
    await db.users.update_one(
        {"_id": current_user["_id"]},
        {"$set": update_data}
    )
    
    # Save battle record
    battle_record = {
        "userId": str(current_user["_id"]),
        "xpEarned": battle_data.xpEarned,
        "status": "WIN" if battle_data.isWin else "LOSS",
        "timestamp": datetime.utcnow()
    }
    await db.battles.insert_one(battle_record)
    
    updated_user = await db.users.find_one({"_id": current_user["_id"]})
    return user_to_response(updated_user)

@api_router.post("/battle/update-hp")
async def update_hp(hp_data: dict, current_user: dict = Depends(get_current_user)):
    """Update user's current HP during battle"""
    new_hp = hp_data.get("currentHp", 100)
    await db.users.update_one(
        {"_id": current_user["_id"]},
        {"$set": {"currentHp": max(0, new_hp)}}
    )
    return {"success": True, "currentHp": max(0, new_hp)}

@api_router.get("/leaderboard", response_model=List[LeaderboardEntry])
async def get_leaderboard():
    users = await db.users.find().sort("totalXp", -1).limit(10).to_list(10)
    return [LeaderboardEntry(
        name=u["name"],
        totalXp=u.get("totalXp", 0),
        currentLevel=u.get("currentLevel", 1),
        avatarId=u.get("avatarId")
    ) for u in users]

# ==================== Seed Data Endpoint ====================

@api_router.post("/seed-data")
async def seed_data():
    """Seed the database with initial subjects and questions"""
    
    # Check if data already exists
    existing_subjects = await db.subjects.count_documents({})
    if existing_subjects > 0:
        return {"message": "Data already seeded"}
    
    # Create subjects
    subjects_data = [
        {
            "name": "Hematology",
            "description": "Study of blood and blood-forming organs"
        },
        {
            "name": "Clinical Chemistry",
            "description": "Chemical analysis of bodily fluids"
        },
        {
            "name": "Microbiology",
            "description": "Study of microorganisms and their effects"
        },
        {
            "name": "Immunology",
            "description": "Study of the immune system"
        },
        {
            "name": "Clinical Microscopy",
            "description": "Microscopic examination of body fluids"
        }
    ]
    
    subject_ids = {}
    for subject in subjects_data:
        result = await db.subjects.insert_one(subject)
        subject_ids[subject["name"]] = str(result.inserted_id)
    
    # Create questions for each subject
    questions_data = [
        # Hematology Questions
        {
            "subjectId": subject_ids["Hematology"],
            "text": "What is the normal range for hemoglobin in adult males?",
            "choices": ["10-12 g/dL", "13-17 g/dL", "18-22 g/dL", "8-10 g/dL"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Hematology"],
            "text": "Which cell is responsible for blood clotting?",
            "choices": ["Red Blood Cells", "White Blood Cells", "Platelets", "Plasma Cells"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Hematology"],
            "text": "What is the most common type of anemia?",
            "choices": ["Pernicious Anemia", "Iron Deficiency Anemia", "Sickle Cell Anemia", "Aplastic Anemia"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Hematology"],
            "text": "What is the lifespan of a red blood cell?",
            "choices": ["60 days", "90 days", "120 days", "150 days"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Hematology"],
            "text": "Which anticoagulant is used for CBC testing?",
            "choices": ["Heparin", "EDTA", "Citrate", "Fluoride"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Hematology"],
            "text": "What does MCV stand for?",
            "choices": ["Mean Cell Volume", "Mean Cell Value", "Minimum Cell Volume", "Maximum Cell Value"],
            "correctAnswerIndex": 0,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Hematology"],
            "text": "Which leukocyte is most abundant in normal blood?",
            "choices": ["Lymphocytes", "Neutrophils", "Monocytes", "Eosinophils"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Hematology"],
            "text": "What is the normal platelet count range?",
            "choices": ["50,000-100,000/μL", "150,000-400,000/μL", "500,000-700,000/μL", "1,000-50,000/μL"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Hematology"],
            "text": "Which condition is characterized by abnormally shaped RBCs?",
            "choices": ["Leukemia", "Thrombocytopenia", "Sickle Cell Disease", "Hemophilia"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Hematology"],
            "text": "What is the primary function of hemoglobin?",
            "choices": ["Blood clotting", "Oxygen transport", "Immune defense", "Nutrient absorption"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        
        # Clinical Chemistry Questions
        {
            "subjectId": subject_ids["Clinical Chemistry"],
            "text": "What is the normal fasting blood glucose level?",
            "choices": ["50-70 mg/dL", "70-100 mg/dL", "120-150 mg/dL", "160-200 mg/dL"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Chemistry"],
            "text": "Which enzyme is elevated in myocardial infarction?",
            "choices": ["Amylase", "Troponin", "Lipase", "ALP"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Chemistry"],
            "text": "What is the primary organ that produces albumin?",
            "choices": ["Kidney", "Liver", "Pancreas", "Spleen"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Chemistry"],
            "text": "Elevated creatinine levels indicate dysfunction of which organ?",
            "choices": ["Heart", "Liver", "Kidney", "Lungs"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Chemistry"],
            "text": "What is the normal range for total cholesterol?",
            "choices": ["Less than 200 mg/dL", "200-250 mg/dL", "250-300 mg/dL", "Above 300 mg/dL"],
            "correctAnswerIndex": 0,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Chemistry"],
            "text": "Which electrolyte is most abundant in extracellular fluid?",
            "choices": ["Potassium", "Calcium", "Sodium", "Magnesium"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Chemistry"],
            "text": "What does HbA1c measure?",
            "choices": ["Current blood sugar", "Average blood sugar over 3 months", "Insulin levels", "Pancreatic function"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Chemistry"],
            "text": "Elevated bilirubin levels can indicate which condition?",
            "choices": ["Diabetes", "Kidney disease", "Liver disease", "Heart disease"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Chemistry"],
            "text": "Which test measures kidney function?",
            "choices": ["ALT", "AST", "BUN", "CK"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Chemistry"],
            "text": "What is the primary function of HDL cholesterol?",
            "choices": ["Increases plaque formation", "Removes cholesterol from arteries", "Stores energy", "Produces hormones"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        
        # Microbiology Questions
        {
            "subjectId": subject_ids["Microbiology"],
            "text": "What is the most common bacterial cause of urinary tract infections?",
            "choices": ["Staphylococcus aureus", "Streptococcus pneumoniae", "Escherichia coli", "Pseudomonas aeruginosa"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Microbiology"],
            "text": "Which staining method is used to identify Mycobacterium tuberculosis?",
            "choices": ["Gram stain", "Acid-fast stain", "Giemsa stain", "Wright stain"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Microbiology"],
            "text": "What color do Gram-positive bacteria appear after Gram staining?",
            "choices": ["Red", "Purple", "Green", "Blue"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Microbiology"],
            "text": "Which medium is used to culture Mycobacterium tuberculosis?",
            "choices": ["Blood agar", "MacConkey agar", "Lowenstein-Jensen medium", "Chocolate agar"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Microbiology"],
            "text": "What type of bacteria is Staphylococcus aureus?",
            "choices": ["Gram-negative rod", "Gram-positive cocci", "Gram-negative cocci", "Gram-positive rod"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Microbiology"],
            "text": "Which test differentiates Staphylococcus from Streptococcus?",
            "choices": ["Oxidase test", "Catalase test", "Coagulase test", "Urease test"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Microbiology"],
            "text": "What is the causative agent of tuberculosis?",
            "choices": ["Mycobacterium leprae", "Mycobacterium tuberculosis", "Mycoplasma pneumoniae", "Legionella pneumophila"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Microbiology"],
            "text": "Which antibiotic is commonly used to treat MRSA?",
            "choices": ["Penicillin", "Amoxicillin", "Vancomycin", "Cephalexin"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Microbiology"],
            "text": "What is the primary mode of transmission for influenza?",
            "choices": ["Blood", "Respiratory droplets", "Fecal-oral", "Skin contact"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Microbiology"],
            "text": "Which microorganism causes malaria?",
            "choices": ["Bacteria", "Virus", "Protozoa", "Fungi"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        
        # Immunology Questions
        {
            "subjectId": subject_ids["Immunology"],
            "text": "Which cells are responsible for antibody production?",
            "choices": ["T cells", "B cells", "NK cells", "Macrophages"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Immunology"],
            "text": "What is the most abundant immunoglobulin in human serum?",
            "choices": ["IgA", "IgG", "IgM", "IgE"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Immunology"],
            "text": "Which type of immunity is provided by vaccines?",
            "choices": ["Natural active", "Natural passive", "Artificial active", "Artificial passive"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Immunology"],
            "text": "What is the primary function of T helper cells?",
            "choices": ["Kill infected cells", "Produce antibodies", "Coordinate immune response", "Phagocytose pathogens"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Immunology"],
            "text": "Which immunoglobulin is involved in allergic reactions?",
            "choices": ["IgA", "IgG", "IgM", "IgE"],
            "correctAnswerIndex": 3,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Immunology"],
            "text": "What is the function of NK (Natural Killer) cells?",
            "choices": ["Produce antibodies", "Kill virus-infected and tumor cells", "Present antigens", "Release histamine"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Immunology"],
            "text": "Which organ is the primary site of T cell maturation?",
            "choices": ["Bone marrow", "Thymus", "Spleen", "Lymph nodes"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Immunology"],
            "text": "What is the role of memory cells in immunity?",
            "choices": ["Immediate pathogen destruction", "Rapid response upon re-exposure", "Complement activation", "Antibody production"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Immunology"],
            "text": "Which test detects HIV antibodies?",
            "choices": ["ELISA", "Western Blot", "Both A and B", "PCR only"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Immunology"],
            "text": "What is an autoimmune disease?",
            "choices": ["Immune system attacks foreign cells", "Immune system attacks own cells", "Lack of immune response", "Overproduction of antibodies"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        
        # Clinical Microscopy Questions
        {
            "subjectId": subject_ids["Clinical Microscopy"],
            "text": "What is the normal pH range of urine?",
            "choices": ["3.0-4.5", "4.5-8.0", "8.0-10.0", "10.0-12.0"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Microscopy"],
            "text": "Which cells in urine indicate urinary tract infection?",
            "choices": ["Red blood cells", "Epithelial cells", "White blood cells", "Transitional cells"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Microscopy"],
            "text": "What does the presence of glucose in urine suggest?",
            "choices": ["Kidney disease", "Diabetes mellitus", "Liver disease", "Heart failure"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Microscopy"],
            "text": "Which crystal is commonly found in acidic urine?",
            "choices": ["Triple phosphate", "Calcium oxalate", "Ammonium biurate", "Calcium phosphate"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Microscopy"],
            "text": "What is the normal specific gravity of urine?",
            "choices": ["1.000-1.010", "1.010-1.025", "1.025-1.040", "1.040-1.050"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Microscopy"],
            "text": "What does proteinuria indicate?",
            "choices": ["Kidney damage", "Liver damage", "Pancreatic damage", "Lung damage"],
            "correctAnswerIndex": 0,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Microscopy"],
            "text": "Which type of cast indicates acute kidney injury?",
            "choices": ["Hyaline casts", "Granular casts", "RBC casts", "Waxy casts"],
            "correctAnswerIndex": 2,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Microscopy"],
            "text": "What is the normal color of urine?",
            "choices": ["Clear", "Yellow to amber", "Red", "Brown"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Microscopy"],
            "text": "Which parasite is commonly found in stool examination?",
            "choices": ["Plasmodium", "Giardia lamblia", "Trypanosoma", "Leishmania"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        },
        {
            "subjectId": subject_ids["Clinical Microscopy"],
            "text": "What does the presence of ketones in urine indicate?",
            "choices": ["Dehydration", "Fat metabolism", "Protein excess", "Vitamin deficiency"],
            "correctAnswerIndex": 1,
            "damagePoints": 10
        }
    ]
    
    await db.questions.insert_many(questions_data)
    
    return {
        "message": "Database seeded successfully",
        "subjects": len(subjects_data),
        "questions": len(questions_data)
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
