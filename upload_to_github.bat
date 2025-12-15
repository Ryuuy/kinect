@echo off
REM 上传代码到GitHub

echo ========================================
echo 上传代码到GitHub
echo ========================================
echo.

REM 检查是否已配置用户信息
git config --global user.name >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Git用户信息未配置
    echo 请先运行: setup_git.bat
    pause
    exit /b 1
)

echo ✅ Git用户信息已配置
git config --global user.name
git config --global user.email
echo.

REM 检查远程仓库
git remote -v >nul 2>&1
if %errorlevel% neq 0 (
    echo 添加远程仓库...
    git remote add origin git@github.com:Ryuuy/kinect.git
    echo ✅ 远程仓库已添加
) else (
    echo ✅ 远程仓库已配置
    git remote -v
)
echo.

REM 显示将要添加的文件
echo 将要添加的文件（MKV和DLL文件会被忽略）:
git status --short
echo.

REM 确认
echo 是否继续？(Y/N)
set /p CONFIRM="> "
if /i not "%CONFIRM%"=="Y" (
    echo 已取消
    pause
    exit /b 0
)

echo.
echo 添加文件...
git add .
echo ✅ 文件已添加
echo.

echo 提交...
git commit -m "Initial commit: Azure Kinect skeleton extraction and velocity analysis"
if %errorlevel% neq 0 (
    echo ⚠️  提交失败，可能没有新文件需要提交
)
echo.

echo 推送到GitHub...
echo 注意：如果是第一次推送，可能需要输入GitHub密码或配置SSH密钥
git push -u origin main
if %errorlevel% neq 0 (
    echo.
    echo ⚠️  推送失败，可能的原因：
    echo    1. 分支名称不是main，尝试: git push -u origin master
    echo    2. SSH密钥未配置，运行: setup_git.bat
    echo    3. 远程仓库不存在，请先在GitHub创建仓库
) else (
    echo.
    echo ✅ 成功推送到GitHub！
    echo 查看: https://github.com/Ryuuy/kinect
)

echo.
pause

