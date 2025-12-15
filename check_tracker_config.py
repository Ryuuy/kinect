"""
检查body tracker的配置选项
"""
import sys
import os
import pykinect_azure as pykinect

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_FILENAME = "second.mkv"
VIDEO_PATH = os.path.join(CURRENT_DIR, VIDEO_FILENAME)

os.environ["K4A_DEPTHENGINE_DIR"] = CURRENT_DIR

def main():
    print("检查Body Tracker的配置选项...")
    
    try:
        k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")
        pykinect.initialize_libraries(track_body=True, module_k4abt_path=k4abt_path)
        
        playback = pykinect.start_playback(VIDEO_PATH)
        playback_calibration = playback.get_calibration()
        bodyTracker = pykinect.start_body_tracker(calibration=playback_calibration)
        
        print("\nBody Tracker对象的所有属性和方法:")
        attrs = [a for a in dir(bodyTracker) if not a.startswith('_')]
        for attr in attrs:
            print(f"   - {attr}")
        
        # 检查是否有传感器方向相关的属性
        print("\n检查可能的传感器方向配置:")
        orientation_keywords = ['orientation', 'sensor', 'direction', 'config']
        for attr in attrs:
            if any(kw in attr.lower() for kw in orientation_keywords):
                try:
                    value = getattr(bodyTracker, attr)
                    print(f"   {attr} = {value}")
                except:
                    pass
        
        # 尝试读取一帧并检查body tracker的内部状态
        print("\n尝试读取一帧并检查:")
        ret, capture = playback.update()
        if ret:
            depth_ret = capture.get_depth_image()
            if isinstance(depth_ret, tuple) and depth_ret[0]:
                print("   深度数据: 有效")
                try:
                    body_frame = bodyTracker.update(capture=capture)
                    print(f"   Body frame: {body_frame}")
                    print(f"   检测到的人体数: {body_frame.get_num_bodies()}")
                except Exception as e:
                    print(f"   Body tracker错误: {e}")
        
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

