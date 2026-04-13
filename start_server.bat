@echo off
set PYTHONPATH=%CD%
set AGENT_MANIFEST_FILE=registries/manifest.hocon
set AGENT_TOOL_PATH=%CD%
for /f "tokens=2 delims==" %%a in ('findstr MISTRAL_API_KEY .env') do set MISTRAL_API_KEY=%%a
echo Starting DARC Server on port 30011...
python -m neuro_san.service.main_loop.server_main_loop --http_port 30011
