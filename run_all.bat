@echo off
REM 一键运行脚本：从视频提取数据并生成速度图

echo ========================================
echo 第一步：从视频提取CSV
echo ========================================
call conda activate kinect_env
python ske.py

if %errorlevel% neq 0 (
    echo.
    echo ❌ 第一步失败，请检查错误信息
    pause
    exit /b 1
)

echo.
echo ========================================
echo 第二步：生成速度图
echo ========================================
python plot_velocity.py

if %errorlevel% neq 0 (
    echo.
    echo ❌ 第二步失败，请检查错误信息
    pause
    exit /b 1
)

echo.
echo ========================================
echo ✅ 完成！结果文件：
echo    - pelvis_data.csv
echo    - velocity_plot.png
echo ========================================
pause

