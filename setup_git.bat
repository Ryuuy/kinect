@echo off
REM Git和GitHub配置脚本

echo ========================================
echo Git和GitHub配置
echo ========================================
echo.

REM 检查Git是否安装
git --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Git未安装，请先安装Git
    echo    下载地址: https://git-scm.com/download/win
    pause
    exit /b 1
)

echo ✅ Git已安装
echo.

REM 配置用户信息
echo 请配置Git用户信息：
echo.
set /p GIT_USERNAME="请输入GitHub用户名: "
set /p GIT_EMAIL="请输入GitHub邮箱: "

git config --global user.name "%GIT_USERNAME%"
git config --global user.email "%GIT_EMAIL%"

echo.
echo ✅ Git用户信息已配置
echo    用户名: %GIT_USERNAME%
echo    邮箱: %GIT_EMAIL%
echo.

REM 检查SSH密钥
echo 检查SSH密钥...
if exist "%USERPROFILE%\.ssh\id_ed25519.pub" (
    echo ✅ 找到SSH密钥
    echo.
    echo 请将以下公钥添加到GitHub:
    echo https://github.com/settings/keys
    echo.
    type "%USERPROFILE%\.ssh\id_ed25519.pub"
    echo.
) else if exist "%USERPROFILE%\.ssh\id_rsa.pub" (
    echo ✅ 找到SSH密钥 (RSA)
    echo.
    echo 请将以下公钥添加到GitHub:
    echo https://github.com/settings/keys
    echo.
    type "%USERPROFILE%\.ssh\id_rsa.pub"
    echo.
) else (
    echo ⚠️  未找到SSH密钥
    echo.
    echo 是否生成新的SSH密钥？(Y/N)
    set /p GENERATE_KEY="> "
    if /i "%GENERATE_KEY%"=="Y" (
        set /p SSH_EMAIL="请输入邮箱（用于SSH密钥）: "
        ssh-keygen -t ed25519 -C "%SSH_EMAIL%"
        echo.
        echo ✅ SSH密钥已生成
        echo 请将以下公钥添加到GitHub:
        echo https://github.com/settings/keys
        echo.
        type "%USERPROFILE%\.ssh\id_ed25519.pub"
        echo.
    )
)

echo.
echo ========================================
echo 下一步操作：
echo ========================================
echo 1. 如果使用SSH，请确保已将SSH公钥添加到GitHub
echo 2. 运行以下命令测试SSH连接:
echo    ssh -T git@github.com
echo 3. 添加远程仓库:
echo    git remote add origin git@github.com:Ryuuy/kinect.git
echo 4. 添加文件并提交:
echo    git add .
echo    git commit -m "Initial commit"
echo 5. 推送到GitHub:
echo    git push -u origin main
echo.
echo 或者运行: upload_to_github.bat
echo ========================================
pause

