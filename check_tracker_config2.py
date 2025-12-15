"""
检查body tracker的配置详情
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
    print("检查Body Tracker的配置详情...")
    
    try:
        k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")
        pykinect.initialize_libraries(track_body=True, module_k4abt_path=k4abt_path)
        
        playback = pykinect.start_playback(VIDEO_PATH)
        playback_calibration = playback.get_calibration()
        bodyTracker = pykinect.start_body_tracker(calibration=playback_calibration)
        
        # 检查tracker配置
        print("\n检查Tracker配置:")
        for model_type in [0, 1]:
            try:
                config = bodyTracker.get_tracker_configuration(model_type)
                print(f"\n   Model type {model_type} 配置:")
                print(f"   配置对象: {config}")
                print(f"   配置类型: {type(config)}")
                print(f"   所有属性: {dir(config)}")
                
                # 检查是否有传感器方向
                for attr in dir(config):
                    if not attr.startswith('_'):
                        try:
                            value = getattr(config, attr)
                            if not callable(value):
                                print(f"   {attr} = {value}")
                        except:
                            pass
            except Exception as e:
                print(f"   Model type {model_type} 配置获取失败: {e}")
        
        # 检查calibration的详细信息
        print("\n检查Calibration信息:")
        try:
            cal = playback_calibration
            print(f"   Calibration类型: {type(cal)}")
            print(f"   Calibration属性: {[a for a in dir(cal) if not a.startswith('_')]}")
        except Exception as e:
            print(f"   无法获取calibration: {e}")
        
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

