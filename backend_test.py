#!/usr/bin/env python3
"""
MedTech Quest Backend API Testing Suite
Tests all backend endpoints comprehensively
"""

import requests
import json
import sys
import time
from typing import Dict, Any, Optional

# Configuration
BASE_URL = "https://medquest-8.preview.emergentagent.com/api"
TEST_USERS = [
    {
        "email": "tester1@medtech.com",
        "password": "test123456",
        "name": "Test Student 1"
    },
    {
        "email": "tester2@medtech.com", 
        "password": "test123456",
        "name": "Test Student 2"
    }
]

class MedTechAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.session = requests.Session()
        self.tokens = {}
        self.users = {}
        self.subjects = []
        self.questions = []
        self.test_results = {
            "passed": 0,
            "failed": 0,
            "errors": []
        }
    
    def log_result(self, test_name: str, success: bool, message: str = ""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        if message:
            print(f"   {message}")
        
        if success:
            self.test_results["passed"] += 1
        else:
            self.test_results["failed"] += 1
            self.test_results["errors"].append(f"{test_name}: {message}")
    
    def make_request(self, method: str, endpoint: str, data: Dict = None, token: str = None) -> Dict[str, Any]:
        """Make HTTP request with error handling"""
        url = f"{self.base_url}{endpoint}"
        headers = {"Content-Type": "application/json"}
        
        if token:
            headers["Authorization"] = f"Bearer {token}"
        
        try:
            if method.upper() == "GET":
                response = self.session.get(url, headers=headers)
            elif method.upper() == "POST":
                response = self.session.post(url, json=data, headers=headers)
            elif method.upper() == "PUT":
                response = self.session.put(url, json=data, headers=headers)
            else:
                return {"error": f"Unsupported method: {method}"}
            
            return {
                "status_code": response.status_code,
                "data": response.json() if response.content else {},
                "success": response.status_code < 400
            }
        except requests.exceptions.RequestException as e:
            return {"error": str(e), "success": False}
        except json.JSONDecodeError as e:
            return {"error": f"JSON decode error: {e}", "success": False}
    
    def test_root_endpoint(self):
        """Test API root endpoint"""
        print("\n=== Testing Root Endpoint ===")
        result = self.make_request("GET", "/")
        
        if result.get("success") and result.get("status_code") == 200:
            data = result.get("data", {})
            if "message" in data:
                self.log_result("Root endpoint", True, f"Message: {data['message']}")
            else:
                self.log_result("Root endpoint", False, "Missing message in response")
        else:
            self.log_result("Root endpoint", False, f"Error: {result.get('error', 'Unknown error')}")
    
    def test_seed_data(self):
        """Seed database with test data"""
        print("\n=== Seeding Database ===")
        result = self.make_request("POST", "/seed-data")
        
        if result.get("success"):
            data = result.get("data", {})
            self.log_result("Database seeding", True, f"Subjects: {data.get('subjects', 0)}, Questions: {data.get('questions', 0)}")
        else:
            # Check if already seeded
            if result.get("status_code") == 200:
                self.log_result("Database seeding", True, "Data already seeded")
            else:
                self.log_result("Database seeding", False, f"Error: {result.get('error', 'Unknown error')}")
    
    def test_user_registration(self):
        """Test user registration"""
        print("\n=== Testing User Registration ===")
        
        for i, user_data in enumerate(TEST_USERS):
            result = self.make_request("POST", "/register", user_data)
            
            if result.get("success") and result.get("status_code") == 200:
                data = result.get("data", {})
                if "access_token" in data and "user" in data:
                    self.tokens[f"user{i+1}"] = data["access_token"]
                    self.users[f"user{i+1}"] = data["user"]
                    self.log_result(f"Register {user_data['name']}", True, f"Token received, User ID: {data['user']['id']}")
                else:
                    self.log_result(f"Register {user_data['name']}", False, "Missing token or user in response")
            else:
                # Check if user already exists
                if result.get("status_code") == 400:
                    self.log_result(f"Register {user_data['name']}", True, "User already exists (expected)")
                else:
                    self.log_result(f"Register {user_data['name']}", False, f"Error: {result.get('error', 'Unknown error')}")
    
    def test_user_login(self):
        """Test user login"""
        print("\n=== Testing User Login ===")
        
        for i, user_data in enumerate(TEST_USERS):
            login_data = {"email": user_data["email"], "password": user_data["password"]}
            result = self.make_request("POST", "/login", login_data)
            
            if result.get("success") and result.get("status_code") == 200:
                data = result.get("data", {})
                if "access_token" in data and "user" in data:
                    self.tokens[f"user{i+1}"] = data["access_token"]
                    self.users[f"user{i+1}"] = data["user"]
                    self.log_result(f"Login {user_data['name']}", True, f"Token received, User ID: {data['user']['id']}")
                else:
                    self.log_result(f"Login {user_data['name']}", False, "Missing token or user in response")
            else:
                self.log_result(f"Login {user_data['name']}", False, f"Error: {result.get('error', 'Unknown error')}")
        
        # Test wrong password
        wrong_data = {"email": TEST_USERS[0]["email"], "password": "wrongpassword"}
        result = self.make_request("POST", "/login", wrong_data)
        
        if result.get("status_code") == 401:
            self.log_result("Login with wrong password", True, "Correctly rejected")
        else:
            self.log_result("Login with wrong password", False, "Should have returned 401")
    
    def test_get_current_user(self):
        """Test get current user endpoint"""
        print("\n=== Testing Get Current User ===")
        
        if not self.tokens:
            self.log_result("Get current user", False, "No tokens available")
            return
        
        # Test with valid token
        token = list(self.tokens.values())[0]
        result = self.make_request("GET", "/me", token=token)
        
        if result.get("success") and result.get("status_code") == 200:
            data = result.get("data", {})
            required_fields = ["id", "email", "name", "currentLevel", "totalXp", "currentHp", "maxHp"]
            if all(field in data for field in required_fields):
                self.log_result("Get current user with token", True, f"User: {data['name']}, Level: {data['currentLevel']}")
            else:
                missing = [f for f in required_fields if f not in data]
                self.log_result("Get current user with token", False, f"Missing fields: {missing}")
        else:
            self.log_result("Get current user with token", False, f"Error: {result.get('error', 'Unknown error')}")
        
        # Test without token
        result = self.make_request("GET", "/me")
        
        if result.get("status_code") in [401, 403]:
            self.log_result("Get current user without token", True, f"Correctly returned {result.get('status_code')} (unauthorized)")
        else:
            self.log_result("Get current user without token", False, f"Should have returned 401 or 403, got {result.get('status_code')}")
    
    def test_subjects_api(self):
        """Test subjects API"""
        print("\n=== Testing Subjects API ===")
        
        result = self.make_request("GET", "/subjects")
        
        if result.get("success") and result.get("status_code") == 200:
            data = result.get("data", [])
            if isinstance(data, list) and len(data) == 5:
                self.subjects = data
                subject_names = [s.get("name", "") for s in data]
                expected_subjects = ["Hematology", "Clinical Chemistry", "Microbiology", "Immunology", "Clinical Microscopy"]
                
                if all(name in subject_names for name in expected_subjects):
                    self.log_result("Get subjects", True, f"Found {len(data)} subjects: {', '.join(subject_names)}")
                else:
                    self.log_result("Get subjects", False, f"Missing expected subjects. Found: {subject_names}")
            else:
                self.log_result("Get subjects", False, f"Expected 5 subjects, got {len(data) if isinstance(data, list) else 'non-list'}")
        else:
            self.log_result("Get subjects", False, f"Error: {result.get('error', 'Unknown error')}")
    
    def test_battle_system(self):
        """Test complete battle system"""
        print("\n=== Testing Battle System ===")
        
        if not self.tokens or not self.subjects:
            self.log_result("Battle system", False, "Missing tokens or subjects")
            return
        
        token = list(self.tokens.values())[0]
        subject_id = self.subjects[0]["id"]  # Use first subject
        
        # Test start battle
        battle_data = {"subjectId": subject_id}
        result = self.make_request("POST", "/battle/start", battle_data, token=token)
        
        if result.get("success") and result.get("status_code") == 200:
            questions = result.get("data", [])
            if isinstance(questions, list) and len(questions) == 10:
                self.questions = questions
                # Verify question structure
                first_q = questions[0]
                required_fields = ["id", "subjectId", "text", "choices", "damagePoints"]
                if all(field in first_q for field in required_fields):
                    self.log_result("Start battle", True, f"Received {len(questions)} questions")
                else:
                    missing = [f for f in required_fields if f not in first_q]
                    self.log_result("Start battle", False, f"Question missing fields: {missing}")
            else:
                self.log_result("Start battle", False, f"Expected 10 questions, got {len(questions) if isinstance(questions, list) else 'non-list'}")
        else:
            self.log_result("Start battle", False, f"Error: {result.get('error', 'Unknown error')}")
            return
        
        # Test answer validation
        if self.questions:
            question = self.questions[0]
            
            # Test correct answer
            answer_data = {"questionId": question["id"], "selectedIndex": 0}  # Assume first choice
            result = self.make_request("POST", "/battle/answer", answer_data, token=token)
            
            if result.get("success") and result.get("status_code") == 200:
                data = result.get("data", {})
                required_fields = ["correct", "correctAnswerIndex", "damage"]
                if all(field in data for field in required_fields):
                    self.log_result("Answer validation", True, f"Correct: {data['correct']}, Damage: {data['damage']}")
                else:
                    missing = [f for f in required_fields if f not in data]
                    self.log_result("Answer validation", False, f"Missing fields: {missing}")
            else:
                self.log_result("Answer validation", False, f"Error: {result.get('error', 'Unknown error')}")
        
        # Test HP update
        hp_data = {"currentHp": 80}
        result = self.make_request("POST", "/battle/update-hp", hp_data, token=token)
        
        if result.get("success") and result.get("status_code") == 200:
            data = result.get("data", {})
            if "success" in data and "currentHp" in data:
                self.log_result("HP update", True, f"HP updated to: {data['currentHp']}")
            else:
                self.log_result("HP update", False, "Missing success or currentHp in response")
        else:
            self.log_result("HP update", False, f"Error: {result.get('error', 'Unknown error')}")
        
        # Test battle end
        user_id = list(self.users.values())[0]["id"]
        end_data = {"userId": user_id, "xpEarned": 50, "isWin": True}
        result = self.make_request("POST", "/battle/end", end_data, token=token)
        
        if result.get("success") and result.get("status_code") == 200:
            data = result.get("data", {})
            required_fields = ["id", "totalXp", "currentLevel", "currentHp"]
            if all(field in data for field in required_fields):
                self.log_result("Battle end", True, f"XP: {data['totalXp']}, Level: {data['currentLevel']}, HP: {data['currentHp']}")
            else:
                missing = [f for f in required_fields if f not in data]
                self.log_result("Battle end", False, f"Missing fields: {missing}")
        else:
            self.log_result("Battle end", False, f"Error: {result.get('error', 'Unknown error')}")
    
    def test_profile_management(self):
        """Test profile management"""
        print("\n=== Testing Profile Management ===")
        
        if not self.tokens:
            self.log_result("Profile management", False, "No tokens available")
            return
        
        token = list(self.tokens.values())[0]
        
        # Test profile update
        profile_data = {
            "name": "Updated Test Student",
            "avatar": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        }
        result = self.make_request("PUT", "/profile", profile_data, token=token)
        
        if result.get("success") and result.get("status_code") == 200:
            data = result.get("data", {})
            if data.get("name") == profile_data["name"]:
                self.log_result("Profile update", True, f"Name updated to: {data['name']}")
            else:
                self.log_result("Profile update", False, "Name not updated correctly")
        else:
            self.log_result("Profile update", False, f"Error: {result.get('error', 'Unknown error')}")
    
    def test_leaderboard(self):
        """Test leaderboard API"""
        print("\n=== Testing Leaderboard ===")
        
        result = self.make_request("GET", "/leaderboard")
        
        if result.get("success") and result.get("status_code") == 200:
            data = result.get("data", [])
            if isinstance(data, list):
                if len(data) > 0:
                    # Check structure of first entry
                    first_entry = data[0]
                    required_fields = ["name", "totalXp", "currentLevel"]
                    if all(field in first_entry for field in required_fields):
                        self.log_result("Leaderboard", True, f"Found {len(data)} entries, top player: {first_entry['name']} (XP: {first_entry['totalXp']})")
                    else:
                        missing = [f for f in required_fields if f not in first_entry]
                        self.log_result("Leaderboard", False, f"Entry missing fields: {missing}")
                else:
                    self.log_result("Leaderboard", True, "Empty leaderboard (expected for new database)")
            else:
                self.log_result("Leaderboard", False, "Response is not a list")
        else:
            self.log_result("Leaderboard", False, f"Error: {result.get('error', 'Unknown error')}")
    
    def test_xp_level_calculation(self):
        """Test XP and level progression"""
        print("\n=== Testing XP/Level Calculation ===")
        
        if not self.tokens:
            self.log_result("XP/Level calculation", False, "No tokens available")
            return
        
        token = list(self.tokens.values())[0]
        user_id = list(self.users.values())[0]["id"]
        
        # Test different XP amounts and verify level calculation
        test_cases = [
            {"xp": 50, "expected_level": 1},   # 0-99 XP = Level 1
            {"xp": 150, "expected_level": 2},  # 100-299 XP = Level 2
            {"xp": 350, "expected_level": 3},  # 300-599 XP = Level 3
        ]
        
        for case in test_cases:
            end_data = {"userId": user_id, "xpEarned": case["xp"], "isWin": True}
            result = self.make_request("POST", "/battle/end", end_data, token=token)
            
            if result.get("success") and result.get("status_code") == 200:
                data = result.get("data", {})
                actual_level = data.get("currentLevel", 0)
                if actual_level >= case["expected_level"]:
                    self.log_result(f"XP calculation ({case['xp']} XP)", True, f"Level: {actual_level}")
                else:
                    self.log_result(f"XP calculation ({case['xp']} XP)", False, f"Expected level >= {case['expected_level']}, got {actual_level}")
            else:
                self.log_result(f"XP calculation ({case['xp']} XP)", False, f"Error: {result.get('error', 'Unknown error')}")
    
    def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting MedTech Quest Backend API Tests")
        print(f"📍 Testing against: {self.base_url}")
        
        # Run tests in logical order
        self.test_root_endpoint()
        self.test_seed_data()
        self.test_user_registration()
        self.test_user_login()
        self.test_get_current_user()
        self.test_subjects_api()
        self.test_battle_system()
        self.test_profile_management()
        self.test_leaderboard()
        self.test_xp_level_calculation()
        
        # Print summary
        print("\n" + "="*50)
        print("📊 TEST SUMMARY")
        print("="*50)
        print(f"✅ Passed: {self.test_results['passed']}")
        print(f"❌ Failed: {self.test_results['failed']}")
        
        if self.test_results['errors']:
            print("\n🔍 FAILED TESTS:")
            for error in self.test_results['errors']:
                print(f"   • {error}")
        
        success_rate = (self.test_results['passed'] / (self.test_results['passed'] + self.test_results['failed'])) * 100
        print(f"\n📈 Success Rate: {success_rate:.1f}%")
        
        if self.test_results['failed'] == 0:
            print("🎉 All tests passed!")
            return True
        else:
            print("⚠️  Some tests failed. Check the details above.")
            return False

if __name__ == "__main__":
    tester = MedTechAPITester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)