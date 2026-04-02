# comprehensive_api_tester.py
import requests
import json
import uuid
import os
import time

# 基础URL - 根据你的实际配置调整
BASE_URL = "http://localhost:8000"
# 如果端点有前缀，使用：
# BASE_URL = "http://localhost:8000/api"

class ComprehensiveAPITester:
    def __init__(self, base_url):
        self.base_url = base_url
        self.created_users = []
        self.created_sessions = []
        self.test_user_id = None
        self.test_session_id = None
        
    def print_result(self, test_name, success, response=None):
        """格式化打印测试结果"""
        status = "✓ 通过" if success else "✗ 失败"
        print(f"{test_name}: {status}")
        if response and not success:
            print(f"  状态码: {response.status_code}")
            try:
                print(f"  响应: {response.text}")
            except:
                pass
        return success
    
    def test_health_check(self):
        """测试健康检查端点"""
        try:
            response = requests.get(f"{self.base_url}/health")
            return self.print_result("健康检查", response.status_code == 200, response)
        except Exception as e:
            print(f"健康检查失败: {e}")
            return False
    
    def test_frontend(self):
        """测试前端页面"""
        try:
            response = requests.get(f"{self.base_url}/")
            return self.print_result("前端页面", response.status_code == 200, response)
        except Exception as e:
            print(f"前端页面测试失败: {e}")
            return False
    
    def test_create_user(self):
        """测试创建用户"""
        try:
            user_data = {
                "user_name": f"test_user_{uuid.uuid4().hex[:8]}",
                "pass_word": "test_password"
            }
            response = requests.post(f"{self.base_url}/users", json=user_data)
            
            if response.status_code == 200:
                data = response.json()
                user_id = data.get('user_id')
                self.created_users.append(user_id)
                self.test_user_id = user_id
                return self.print_result("创建用户", True, response)
            else:
                return self.print_result("创建用户", False, response)
        except Exception as e:
            print(f"创建用户失败: {e}")
            return False
    
    def test_get_users(self):
        """测试获取用户列表"""
        try:
            response = requests.get(f"{self.base_url}/users")
            return self.print_result("获取用户列表", response.status_code == 200, response)
        except Exception as e:
            print(f"获取用户列表失败: {e}")
            return False
    
    def test_get_user(self):
        """测试获取特定用户信息"""
        if not self.test_user_id:
            print("获取特定用户: 跳过（无测试用户）")
            return False
            
        try:
            response = requests.get(f"{self.base_url}/users/{self.test_user_id}")
            return self.print_result("获取特定用户", response.status_code == 200, response)
        except Exception as e:
            print(f"获取特定用户失败: {e}")
            return False
    
    def test_update_user(self):
        """测试更新用户信息"""
        if not self.test_user_id:
            print("更新用户: 跳过（无测试用户）")
            return False
            
        try:
            update_data = {
                "user_id": self.test_user_id,
                "user_name": f"updated_user_{uuid.uuid4().hex[:4]}",
                "pass_word": "updated_password"
            }
            response = requests.put(f"{self.base_url}/users/{self.test_user_id}", json=update_data)
            return self.print_result("更新用户", response.status_code == 200, response)
        except Exception as e:
            print(f"更新用户失败: {e}")
            return False
    
    def test_chat_stream(self):
        """测试聊天流"""
        if not self.test_user_id:
            print("聊天流: 跳过（无测试用户）")
            return False
            
        try:
            chat_data = {
                "session_id": str(uuid.uuid4()),
                "user_info": {
                    "user_id": self.test_user_id,
                    "user_name": "test_user",
                    "pass_word": "test_pass"
                },
                "message": "你好，这是一个测试消息"
            }
            
            self.test_session_id = chat_data["session_id"]
            self.created_sessions.append(self.test_session_id)
            
            response = requests.post(
                f"{self.base_url}/chat-stream", 
                json=chat_data,
                stream=True,
                timeout=30
            )
            
            success = response.status_code == 200
            if success:
                # 尝试读取一些流数据
                try:
                    for line in response.iter_lines():
                        if line:
                            # 只读取第一条消息作为测试
                            break
                except:
                    pass
                    
            return self.print_result("聊天流", success, response)
        except Exception as e:
            print(f"聊天流测试失败: {e}")
            return False
    
    def test_get_sessions(self):
        """测试获取所有会话"""
        try:
            response = requests.get(f"{self.base_url}/sessions")
            return self.print_result("获取所有会话", response.status_code == 200, response)
        except Exception as e:
            print(f"获取所有会话失败: {e}")
            return False
    
    def test_get_session(self):
        """测试获取特定会话"""
        if not self.test_session_id:
            print("获取特定会话: 跳过（无测试会话）")
            return False
            
        try:
            response = requests.get(f"{self.base_url}/session/{self.test_session_id}")
            return self.print_result("获取特定会话", response.status_code == 200, response)
        except Exception as e:
            print(f"获取特定会话失败: {e}")
            return False
    
    def test_get_user_sessions(self):
        """测试获取用户的所有会话"""
        if not self.test_user_id:
            print("获取用户会话: 跳过（无测试用户）")
            return False
            
        try:
            response = requests.get(f"{self.base_url}/user-sessions/{self.test_user_id}")
            return self.print_result("获取用户会话", response.status_code == 200, response)
        except Exception as e:
            print(f"获取用户会话失败: {e}")
            return False
    
    def test_get_raw_data(self):
        """测试获取原始数据列表"""
        try:
            response = requests.get(f"{self.base_url}/raw_data")
            return self.print_result("获取原始数据列表", response.status_code == 200, response)
        except Exception as e:
            print(f"获取原始数据列表失败: {e}")
            return False
    
    def test_get_deleted_data(self):
        """测试获取已处理数据列表"""
        try:
            response = requests.get(f"{self.base_url}/deleted_data")
            return self.print_result("获取已处理数据列表", response.status_code == 200, response)
        except Exception as e:
            print(f"获取已处理数据列表失败: {e}")
            return False
    
    def test_upload_vectors(self):
        """测试向量上传"""
        try:
            response = requests.post(f"{self.base_url}/upload_vectors")
            return self.print_result("上传向量", response.status_code == 200, response)
        except Exception as e:
            print(f"上传向量测试失败: {e}")
            return False
    
    def test_upload_raw_data(self):
        """测试上传原始数据"""
        try:
            # 创建一个临时测试目录和文件
            test_dir = "test_upload_dir"
            os.makedirs(test_dir, exist_ok=True)
            
            # 创建一个测试文件
            test_file = os.path.join(test_dir, "test_file.txt")
            with open(test_file, 'w', encoding='utf-8') as f:
                f.write("这是一个测试文件内容")
            
            # 测试上传
            response = requests.post(f"{self.base_url}/upload_raw_data?file_path_dir={os.path.abspath(test_dir)}")
            
            # 清理测试目录
            try:
                os.remove(test_file)
                os.rmdir(test_dir)
            except:
                pass
                
            return self.print_result("上传原始数据", response.status_code == 200, response)
        except Exception as e:
            print(f"上传原始数据测试失败: {e}")
            return False
    
    def test_delete_session(self):
        """测试删除会话"""
        if not self.test_session_id:
            print("删除会话: 跳过（无测试会话）")
            return False
            
        try:
            response = requests.delete(f"{self.base_url}/sessions/{self.test_session_id}")
            success = response.status_code == 200
            if success:
                self.created_sessions.remove(self.test_session_id)
                self.test_session_id = None
            return self.print_result("删除会话", success, response)
        except Exception as e:
            print(f"删除会话失败: {e}")
            return False
    
    def test_delete_user(self):
        """测试删除用户"""
        if not self.test_user_id:
            print("删除用户: 跳过（无测试用户）")
            return False
            
        try:
            response = requests.delete(f"{self.base_url}/users/{self.test_user_id}")
            success = response.status_code == 200
            if success:
                self.created_users.remove(self.test_user_id)
                self.test_user_id = None
            return self.print_result("删除用户", success, response)
        except Exception as e:
            print(f"删除用户失败: {e}")
            return False
    
    def cleanup(self):
        """清理测试创建的资源"""
        print("\n正在清理测试资源...")
        
        # 删除创建的会话
        for session_id in self.created_sessions[:]:
            try:
                requests.delete(f"{self.base_url}/sessions/{session_id}")
                self.created_sessions.remove(session_id)
            except:
                pass
        
        # 删除创建的用户
        for user_id in self.created_users[:]:
            try:
                requests.delete(f"{self.base_url}/users/{user_id}")
                self.created_users.remove(user_id)
            except:
                pass
        
        print("清理完成")
    
    def run_all_tests(self):
        """运行所有测试"""
        print("=" * 60)
        print("开始全面API端点测试")
        print("=" * 60)
        
        # 测试顺序很重要，有些测试依赖于前面的测试
        tests = [
            ("健康检查", self.test_health_check),
            ("前端页面", self.test_frontend),
            ("创建用户", self.test_create_user),
            ("获取用户列表", self.test_get_users),
            ("获取特定用户", self.test_get_user),
            ("更新用户", self.test_update_user),
            ("聊天流", self.test_chat_stream),
            ("获取所有会话", self.test_get_sessions),
            ("获取特定会话", self.test_get_session),
            ("获取用户会话", self.test_get_user_sessions),
            ("获取原始数据", self.test_get_raw_data),
            ("获取已处理数据", self.test_get_deleted_data),
            ("上传原始数据", self.test_upload_raw_data),
            ("上传向量", self.test_upload_vectors),
            ("删除会话", self.test_delete_session),
            ("删除用户", self.test_delete_user),
        ]
        
        results = []
        for test_name, test_func in tests:
            print(f"\n测试: {test_name}")
            try:
                result = test_func()
                results.append((test_name, result))
            except Exception as e:
                print(f"✗ {test_name} 测试异常: {e}")
                results.append((test_name, False))
            
            # 短暂暂停，避免请求过快
            time.sleep(0.5)
        
        # 汇总结果
        print("\n" + "=" * 60)
        print("测试结果汇总")
        print("=" * 60)
        
        passed = 0
        for test_name, result in results:
            status = "✓ 通过" if result else "✗ 失败"
            print(f"{test_name}: {status}")
            if result:
                passed += 1
        
        print(f"\n总测试数: {len(tests)}, 通过: {passed}, 失败: {len(tests) - passed}")
        
        # 清理资源
        self.cleanup()
        
        return passed == len(tests)

def diagnose_routes():
    """诊断可用的路由"""
    print("路由诊断...")
    endpoints = [
        "/health",
        "/users", 
        "/sessions",
        "/raw_data",
        "/deleted_data",
        "/user-sessions/test",
        "/session/test"
    ]
    
    for endpoint in endpoints:
        try:
            response = requests.get(f"http://localhost:8000{endpoint}", timeout=2)
            print(f"  GET {endpoint}: {response.status_code}")
        except Exception as e:
            print(f"  GET {endpoint}: 错误 - {e}")
    
    # 测试POST端点
    post_endpoints = ["/users", "/chat-stream", "/upload_vectors", "/upload_raw_data"]
    for endpoint in post_endpoints:
        try:
            response = requests.post(f"http://localhost:8000{endpoint}", timeout=2)
            print(f"  POST {endpoint}: {response.status_code}")
        except Exception as e:
            print(f"  POST {endpoint}: 错误 - {e}")

if __name__ == "__main__":
    print("提示: 请确保服务器正在 localhost:8000 运行")
    
    # 先诊断路由
    diagnose_routes()
    
    input("\n按 Enter 键开始全面测试...")
    
    tester = ComprehensiveAPITester(BASE_URL)
    success = tester.run_all_tests()
    
    if success:
        print("\n🎉 所有测试通过！")
    else:
        print("\n❌ 部分测试失败，请检查服务器状态和日志")
    
    exit(0 if success else 1)