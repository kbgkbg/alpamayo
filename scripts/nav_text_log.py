"""모델이 실제로 받은 길 안내문을, 바뀐 시각과 함께 보여준다. AlpaSim 컨테이너 안에서 실행한다.

사용법: nav_text_log.py <실행 이름>...   (results 폴더를 /r에 붙인다)
"""
import asyncio,glob,sys
from alpasim_utils.logs import async_read_pb_log
async def go(asl):
    last=None;t0=None;out=[]
    async for e in async_read_pb_log(asl):
        if e.WhichOneof("log_entry")=="navigation_instruction":
            n=e.navigation_instruction; t0=t0 or n.timestamp_us
            if n.instruction_text!=last: last=n.instruction_text; out.append((round((n.timestamp_us-t0)/1e6,1),last))
    return out
for run in sys.argv[1:]:
    for a in sorted(glob.glob(f"/r/{run}/run/rollouts/*/*/rollout.asl")):
        o=asyncio.run(go(a)); print(run,a.split("/")[-3][7:15],len(o),o)
