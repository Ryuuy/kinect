# DLL文件说明

## 📍 DLL路径设置

代码中**没有指定C盘路径**，所有DLL都从**当前工作文件夹**（`D:\kinect_folder`）加载。

### 关键代码位置

在 `ske.py` 中：

```python
# 第15行：获取当前脚本所在目录
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
# 结果：D:\kinect_folder

# 第20行：设置深度引擎DLL路径
os.environ["K4A_DEPTHENGINE_DIR"] = CURRENT_DIR
# 指向：D:\kinect_folder

# 第32行：指定k4abt.dll路径
k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")
# 指向：D:\kinect_folder\k4abt.dll
```

## ⚠️ 重要：不能删除的DLL文件

以下DLL文件**必须保留**在当前文件夹中：

### 必需的DLL（代码直接指定）

1. **`k4abt.dll`** - 身体追踪库
   - 代码第32行明确指定：`k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")`
   - **不能删除！**

2. **`depthengine_2_0.dll`** - 深度引擎
   - 代码第20行通过环境变量指定：`K4A_DEPTHENGINE_DIR = CURRENT_DIR`
   - **不能删除！**

### 可能需要的DLL（依赖库）

3. **`k4a.dll`** - Azure Kinect核心库
   - 通常被k4abt.dll依赖
   - **建议保留**

4. **`k4arecord.dll`** - 录制功能库
   - 用于播放MKV文件
   - **建议保留**

### GPU加速相关DLL（如果使用GPU）

5. **CUDA相关DLL**（如果使用GPU加速）：
   - `cublas64_11.dll`
   - `cudart64_110.dll`
   - `cudnn64_8.dll`
   - `onnxruntime_providers_cuda.dll`
   - 等等...
   - **如果使用GPU，不能删除！**

6. **ONNX模型文件**：
   - `dnn_model_2_0_op11.onnx` - 身体追踪模型
   - **不能删除！**

## 🔍 如何检查DLL路径

运行代码时，会打印工作目录：
```
📂 工作目录: D:\kinect_folder
```

这个目录下的DLL文件会被使用。

## 💡 如果DLL文件缺失

如果删除了必需的DLL文件，运行 `ske.py` 时会报错：

```
❌ 错误: 找不到 k4abt.dll
或
❌ 错误: 找不到 depthengine_2_0.dll
```

## 📝 总结

- ✅ **代码使用当前文件夹的DLL**（`D:\kinect_folder`）
- ❌ **没有指定C盘路径**
- ⚠️ **不能删除必需的DLL文件**（特别是 `k4abt.dll` 和 `depthengine_2_0.dll`）

