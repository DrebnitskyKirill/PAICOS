import requests
import sys
import json
from datetime import datetime

class PAICOSAPITester:
    def __init__(self, base_url="https://smart-delegate-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.current_user = None
        self.session_id = f"test_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=30)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")
                self.failed_tests.append({
                    "test": name,
                    "expected": expected_status,
                    "actual": response.status_code,
                    "response": response.text[:200]
                })
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.failed_tests.append({
                "test": name,
                "error": str(e)
            })
            return False, {}

    def test_health_check(self):
        """Test health endpoint"""
        return self.run_test("Health Check", "GET", "health", 200)

    def test_create_user(self):
        """Test user creation"""
        user_data = {
            "name": f"Test User {datetime.now().strftime('%H%M%S')}",
            "email": f"test_{datetime.now().strftime('%H%M%S')}@paicos.ai"
        }
        
        success, response = self.run_test("Create User", "POST", "users", 200, data=user_data)
        if success and 'id' in response:
            self.current_user = response
            print(f"   Created user with ID: {self.current_user['id']}")
            return True
        return False

    def test_get_user(self):
        """Test getting user by ID"""
        if not self.current_user:
            print("❌ No user created, skipping get user test")
            return False
            
        return self.run_test(
            "Get User", 
            "GET", 
            f"users/{self.current_user['id']}", 
            200
        )[0]

    def test_get_services(self):
        """Test getting available services"""
        success, response = self.run_test("Get Services", "GET", "services", 200)
        if success and isinstance(response, list) and len(response) > 0:
            print(f"   Found {len(response)} services")
            return True
        return False

    def test_grant_permission(self):
        """Test granting service permission"""
        if not self.current_user:
            print("❌ No user created, skipping permission test")
            return False
            
        permission_data = {
            "service_name": "google_calendar",
            "permission_level": "read"
        }
        
        return self.run_test(
            "Grant Permission", 
            "POST", 
            f"users/{self.current_user['id']}/permissions", 
            200, 
            data=permission_data
        )[0]

    def test_get_permissions(self):
        """Test getting user permissions"""
        if not self.current_user:
            print("❌ No user created, skipping get permissions test")
            return False
            
        return self.run_test(
            "Get User Permissions", 
            "GET", 
            f"users/{self.current_user['id']}/permissions", 
            200
        )[0]

    def test_create_task(self):
        """Test task creation"""
        if not self.current_user:
            print("❌ No user created, skipping task creation test")
            return False
            
        task_data = {
            "user_id": self.current_user['id'],
            "title": "Test Task",
            "description": "This is a test task created by automated testing",
            "requires_confirmation": True
        }
        
        return self.run_test("Create Task", "POST", "tasks", 200, data=task_data)[0]

    def test_get_user_tasks(self):
        """Test getting user tasks"""
        if not self.current_user:
            print("❌ No user created, skipping get tasks test")
            return False
            
        return self.run_test(
            "Get User Tasks", 
            "GET", 
            f"users/{self.current_user['id']}/tasks", 
            200
        )[0]

    def test_chat_message(self):
        """Test AI chat functionality"""
        if not self.current_user:
            print("❌ No user created, skipping chat test")
            return False
            
        chat_data = {
            "user_id": self.current_user['id'],
            "session_id": self.session_id,
            "message": "Привет! Можешь помочь мне создать задачу на завтра?"
        }
        
        print("   Testing AI chat (this may take a few seconds)...")
        success, response = self.run_test("AI Chat Message", "POST", "chat", 200, data=chat_data)
        
        if success and 'response' in response:
            print(f"   AI Response: {response['response'][:100]}...")
            return True
        return False

    def test_get_service_data(self):
        """Test getting mock service data"""
        if not self.current_user:
            print("❌ No user created, skipping service data test")
            return False
            
        return self.run_test(
            "Get Service Data", 
            "GET", 
            "services/google_calendar/data", 
            200,
            params={"user_id": self.current_user['id']}
        )[0]

    def test_get_audit_logs(self):
        """Test getting audit logs"""
        if not self.current_user:
            print("❌ No user created, skipping audit logs test")
            return False
            
        return self.run_test(
            "Get Audit Logs", 
            "GET", 
            f"users/{self.current_user['id']}/audit", 
            200
        )[0]

def main():
    print("🚀 Starting PAICOS API Testing...")
    print("=" * 50)
    
    tester = PAICOSAPITester()
    
    # Test sequence
    tests = [
        ("Health Check", tester.test_health_check),
        ("Create User", tester.test_create_user),
        ("Get User", tester.test_get_user),
        ("Get Services", tester.test_get_services),
        ("Grant Permission", tester.test_grant_permission),
        ("Get Permissions", tester.test_get_permissions),
        ("Create Task", tester.test_create_task),
        ("Get User Tasks", tester.test_get_user_tasks),
        ("AI Chat Message", tester.test_chat_message),
        ("Get Service Data", tester.test_get_service_data),
        ("Get Audit Logs", tester.test_get_audit_logs),
    ]
    
    for test_name, test_func in tests:
        try:
            test_func()
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {str(e)}")
            tester.failed_tests.append({
                "test": test_name,
                "error": str(e)
            })
    
    # Print results
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS")
    print("=" * 50)
    print(f"Tests run: {tester.tests_run}")
    print(f"Tests passed: {tester.tests_passed}")
    print(f"Tests failed: {tester.tests_run - tester.tests_passed}")
    print(f"Success rate: {(tester.tests_passed / tester.tests_run * 100):.1f}%")
    
    if tester.failed_tests:
        print("\n❌ FAILED TESTS:")
        for failure in tester.failed_tests:
            print(f"  - {failure.get('test', 'Unknown')}: {failure.get('error', failure.get('response', 'Unknown error'))}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())