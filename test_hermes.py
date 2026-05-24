import asyncio, os, sys

async def test():
    try:
        cmd = ['C:/Users/91010/AppData/Local/hermes/hermes-agent/.venv/Scripts/hermes.exe', 'chat', '-q', '你好', '-Q']
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env={**os.environ, 'PYTHONUNBUFFERED': '1', 'FORCE_COLOR': '0'}
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
        print('STDOUT:', stdout.decode('utf-8', errors='replace')[:500])
        if stderr:
            print('STDERR:', stderr.decode('utf-8', errors='replace')[:500])
    except asyncio.TimeoutError:
        print('TIMEOUT')
    except Exception as e:
        print('ERROR TYPE:', type(e).__name__)
        print('ERROR ARGS:', e.args)
        import traceback
        tb = traceback.format_exc()
        print('TRACEBACK:')
        print(tb)

asyncio.run(test())
