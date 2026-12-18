@echo off
rem Build the optional Windows thread cycle counter in an x64 developer prompt.
setlocal
pushd "%~dp0.." || exit /b 1
if exist "runs\field-2\lock.json" (
    echo This checkout already contains a registered study.
    exit /b 1
)
for /f "delims=" %%V in ('node.exe -p process.versions.node') do set "NODE_VERSION=%%V"
set "SDK=%LOCALAPPDATA%\node-gyp\Cache\%NODE_VERSION%"
if not "%~1"=="" set "SDK=%~f1"
if not exist "%SDK%\include\node\node_api.h" goto missing
if not exist "%SDK%\x64\node.lib" goto missing
if not exist "runs\tools\cycles" mkdir "runs\tools\cycles" || exit /b 1
pushd "runs\tools\cycles" || exit /b 1
cl /nologo /O2 /LD /I"%SDK%\include\node" "..\..\..\native\cycles.cpp" /link "%SDK%\x64\node.lib" /OUT:cycles.node || exit /b 1
node.exe -e "const c=require('./cycles.node'); console.log('Thread cycles',c.cycles())" || exit /b 1
popd
popd
exit /b 0

:missing
echo Missing Node headers or x64\node.lib for Node %NODE_VERSION%.
echo Install the matching Node SDK with node-gyp or pass its directory as the first argument.
exit /b 1
