"""
简单测试脚本：检查MKV文件是否包含深度数据
"""
import os
import sys
import pykinect_azure as pykinect

# 设置UTF-8编码以支持emoji
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_FILENAME = "second.mkv"
VIDEO_PATH = os.path.join(CURRENT_DIR, VIDEO_FILENAME)

os.environ["K4A_DEPTHENGINE_DIR"] = CURRENT_DIR

def main():
    print("="*50)
    print("检查MKV文件中的深度数据...")
    print("="*50)
    
    try:
        k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")
        pykinect.initialize_libraries(track_body=True, module_k4abt_path=k4abt_path)
        
        playback = pykinect.start_playback(VIDEO_PATH)
        
        # 检查playback的所有方法
        print("\nPlayback对象的所有方法:")
        methods = [m for m in dir(playback) if not m.startswith('_')]
        for method in methods:
            print(f"   - {method}")
        
        # 尝试所有可能的配置方法
        config_methods = [
            'set_depth_track_enabled',
            'set_color_track_enabled',
            'set_ir_track_enabled',
            'set_imu_track_enabled',
            'get_depth_track_enabled',
            'get_color_track_enabled',
            'get_ir_track_enabled',
            'get_imu_track_enabled',
        ]
        
        print("\n尝试配置方法:")
        for method_name in config_methods:
            if hasattr(playback, method_name):
                try:
                    if method_name.startswith('set_'):
                        # 设置方法
                        if 'depth' in method_name:
                            getattr(playback, method_name)(True)
                            print(f"   [OK] {method_name}(True) - 成功")
                        elif 'color' in method_name:
                            getattr(playback, method_name)(True)
                            print(f"   [OK] {method_name}(True) - 成功")
                        else:
                            getattr(playback, method_name)(True)
                            print(f"   [OK] {method_name}(True) - 成功")
                    else:
                        # 获取方法
                        value = getattr(playback, method_name)()
                        print(f"   [INFO] {method_name}() = {value}")
                except Exception as e:
                    print(f"   [FAIL] {method_name} - 失败: {e}")
        
        # 尝试读取多帧
        print("\n尝试读取帧并检查深度数据:")
        max_frames = 10
        found_depth = False
        
        for i in range(max_frames):
            ret, capture = playback.update()
            if not ret:
                print(f"   第 {i+1} 帧: 读取失败")
                break
            
            depth_ret = capture.get_depth_image()
            if isinstance(depth_ret, tuple):
                has_depth = depth_ret[0] and depth_ret[1] is not None
            else:
                has_depth = depth_ret is not None
            
            if has_depth:
                print(f"   [OK] 第 {i+1} 帧: 找到深度数据！")
                found_depth = True
                break
            else:
                print(f"   [FAIL] 第 {i+1} 帧: 无深度数据")
        
        if not found_depth:
            print("\n[WARNING] 在前10帧中都没有找到深度数据")
            print("   可能的原因:")
            print("   1. MKV文件不包含深度数据流")
            print("   2. 深度数据流没有被正确读取")
            print("   3. playback配置问题")
        else:
            print("\n[SUCCESS] 成功找到深度数据！")
        
    except Exception as e:
        print(f"\n[ERROR] 错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

